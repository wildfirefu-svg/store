#!/usr/bin/env python3
"""
BaZi Analysis API Server — FastAPI REST layer.
Exposes all tools as HTTP endpoints.

Usage:
    python api_server.py
    uvicorn api_server:app --reload --port 8000
    Open http://localhost:8000/docs for Swagger UI.
"""

import asyncio
import calendar
import hashlib
import hmac
import importlib.util
import json
import logging
import os
import re
import secrets
import sys
import tempfile
import threading
import time
from collections import defaultdict
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import (
    FileResponse,
    HTMLResponse,
    JSONResponse,
    PlainTextResponse,
    Response,
    StreamingResponse,
)
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator, model_validator

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'knowledge-base'))

# R-37：静态资源与模板一律按本文件位置解析，不依赖进程工作目录。
# 旧写法 `StaticFiles(directory="static")` 在非仓库根启动时 import 期就抛
# RuntimeError: Directory 'static' does not exist。
BASE_DIR = Path(__file__).resolve().parent

import analysis_conditions
import analysis_validator
import rule_registry
import archive_contract
import bazi_report_validator
import claude_api
import data_store
import user_data
from auto_analyzer import auto_analyze as _auto_analyze
import bazi_calculator
from bazi_calculator import (
    LOCATION_NOT_PROVIDED,
    calculate_true_solar_time,
    compute_chart,
    enumerate_hour_candidates,
)
from claude_api import stream_chat as _stream_claude
from config import (
    API_HOST,
    API_PORT,
    CHART_CACHE_SIZE,
    CORS_ORIGIN_LIST,
    LOG_FILE,
    LOG_LEVEL,
    MAX_BODY_SIZE,
    RATE_LIMIT_CLEAN_INTERVAL,
    RATE_LIMIT_EXEMPT,
    RATE_LIMITS,
)
from lunar_calendar import LunarConversionError, lunar_to_solar
from prompt_engine import PromptEngine

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    filename=LOG_FILE or None,
)
logger = logging.getLogger('api')

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown lifecycle."""
    logger.info('BaZi Analysis API starting')
    # D05/D08：旧版放在程序目录的库一次性迁移到用户目录（一致性备份，不覆盖已有目标）
    try:
        migrated = data_store.migrate_legacy_default_db()
        if migrated:
            logger.warning("Migrated legacy user DB to %s", migrated)
    except Exception as e:  # noqa: BLE001
        logger.warning("Failed to migrate legacy user DB: %s", e)
    # 重启恢复：上次进程遗留的 pending 请求，其外部调用结果未知，必须标记而不是永久挂起
    try:
        recovered = data_store.recover_stale_model_requests(stale_after_seconds=0)
        if recovered:
            logger.warning("Recovered %d stale model request(s) as unknown", recovered)
    except Exception as e:  # noqa: BLE001
        logger.warning("Failed to recover stale model requests: %s", e)
    # R-61：上一进程还在 processing 的 PDF 任务，重启后必须能被认出「被打断了」
    try:
        interrupted = data_store.interrupt_active_pdf_jobs('recovered_after_restart')
        if interrupted:
            logger.warning("Marked %d PDF job(s) as interrupted after restart", interrupted)
    except Exception as e:  # noqa: BLE001
        logger.warning("Failed to recover PDF jobs: %s", e)
    yield
    # Shutdown
    logger.info("Shutting down...")
    chart_cache._cache.clear()
    # R-61：确认退出时把仍在跑的任务标为 interrupted，并只删除本进程自己创建的临时文件
    try:
        pending = data_store.interrupt_active_pdf_jobs('interrupted_by_shutdown')
        if pending:
            logger.warning("Marked %d PDF job(s) as interrupted at shutdown", pending)
    except Exception as e:  # noqa: BLE001
        logger.warning("Failed to mark in-flight PDF jobs: %s", e)
    with _pdf_jobs_lock:
        for job in list(_pdf_jobs.values()):
            for path in [job.get('pdf_path', '')] + list(job.get('tmp_paths', ())):
                if path and os.path.isfile(path):
                    try: os.unlink(path)
                    except Exception: pass
        _pdf_jobs.clear()
    logger.info("Shutdown complete.")


app = FastAPI(
    title="BaZi Analysis API",
    description="八字命理分析 REST API — 排盘、择日、流年、取名、案例检索、知识库搜索",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGIN_LIST if CORS_ORIGIN_LIST else ["*"],
                    allow_methods=["*"], allow_headers=["*"])


@app.exception_handler(LunarConversionError)
async def lunar_conversion_error_handler(request: Request, exc: LunarConversionError):
    """农历转换失败 → 422 结构化错误（D01：API/MCP/桌面统一口径）。"""
    logger.warning(f"Lunar conversion failed: {exc.to_dict()}")
    return JSONResponse(status_code=422, content={'error': exc.to_dict()})

# ============================================================
# RATE LIMITER — per-IP sliding window
# ============================================================

# Limits loaded from config.py (env-overridable)
_RATE_LIMITS = RATE_LIMITS
_RATE_LIMIT_EXEMPT = RATE_LIMIT_EXEMPT
_hits = defaultdict(list)  # ip -> [timestamps]
_hits_lock = threading.Lock()
_CLEAN_INTERVAL = RATE_LIMIT_CLEAN_INTERVAL
_last_clean = time.time()


def _clean_old_hits(now):
    global _last_clean
    if now - _last_clean < _CLEAN_INTERVAL:
        return
    _last_clean = now
    with _hits_lock:
        stale = []
        for ip, timestamps in _hits.items():
            timestamps[:] = [t for t in timestamps if now - t < 120]
            if not timestamps:
                stale.append(ip)
        for ip in stale:
            del _hits[ip]


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    path = request.url.path

    # Skip rate limiting for static files, health, etc.
    for exempt in _RATE_LIMIT_EXEMPT:
        if path == exempt or path.startswith(exempt + "/") or path.startswith(exempt + "?"):
            return await call_next(request)

    now = time.time()
    _clean_old_hits(now)

    # Determine limit for this path
    max_req, window = _RATE_LIMITS.get("default")
    limit_key = "default"
    for prefix, limit in _RATE_LIMITS.items():
        if prefix != "default" and path.startswith(prefix):
            max_req, window = limit
            limit_key = prefix
            break

    # Client IP
    ip = request.client.host if request.client else "unknown"
    hit_key = f"{ip}:{limit_key}"
    with _hits_lock:
        timestamps = _hits[hit_key]
        timestamps[:] = [t for t in timestamps if now - t < window]

        if len(timestamps) >= max_req:
            retry_after = int(window - (now - timestamps[0]))
            _inc_metric('rate_limit_hits')
            return JSONResponse(
                status_code=429,
                content={"detail": f"请求过于频繁，请 {retry_after} 秒后重试"},
                headers={"Retry-After": str(retry_after), "X-RateLimit-Limit": str(max_req)},
            )

        timestamps.append(now)
    _inc_metric('requests_total')
    response = await call_next(request)
    return response


# ============================================================
# AUTH MIDDLEWARE — optional API key protection
# ============================================================

def _load_auth_key(key_file: str | None = None):
    """Load API key from env var or local file. Empty string = auth disabled."""
    key = os.environ.get("BAZI_API_KEY", "")
    if key:
        return key
    if key_file is None:
        key_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".bazi_api_key")
    try:
        with open(key_file, "r") as f:
            return f.read().strip()
    except FileNotFoundError:
        return ""

_BAZI_API_KEY = _load_auth_key()

# ---- 会话鉴权（桌面 / 同源网页）----
# 页面不保存长期 key：登录时提交一次，服务端校验后签发短期、不透明、仅会话用途的 token，
# 放在 HttpOnly cookie 里。进程重启即失效（纯内存），不落盘、不进日志、不进静态产物。
SESSION_COOKIE = "bazi_session"
SESSION_TTL_SECONDS = max(60, int(os.environ.get("BAZI_SESSION_TTL", str(8 * 3600))))
_SESSIONS: dict[str, float] = {}
_SESSIONS_MAX = 512


def _prune_sessions(now: float | None = None) -> None:
    now = time.time() if now is None else now
    for token, exp in list(_SESSIONS.items()):
        if exp <= now:
            _SESSIONS.pop(token, None)


def _issue_session() -> tuple[str, int]:
    """签发会话 token，返回 (token, 有效期秒数)。仅内存保存，重启即失效。"""
    _prune_sessions()
    if len(_SESSIONS) >= _SESSIONS_MAX:
        _SESSIONS.pop(min(_SESSIONS, key=_SESSIONS.get), None)
    token = secrets.token_urlsafe(32)
    _SESSIONS[token] = time.time() + SESSION_TTL_SECONDS
    return token, SESSION_TTL_SECONDS


def _session_valid(token: str) -> bool:
    exp = _SESSIONS.get(token or "")
    if not exp:
        return False
    if exp <= time.time():
        _SESSIONS.pop(token, None)
        return False
    return True


def _key_matches(candidate: str) -> bool:
    return bool(_BAZI_API_KEY) and hmac.compare_digest(candidate or "", _BAZI_API_KEY)


def _same_origin(request: Request) -> bool:
    """cookie 认证下写操作必须同源：Origin 的 netloc 与 Host 一致。"""
    origin = request.headers.get("origin", "")
    if not origin:
        return False
    from urllib.parse import urlsplit

    netloc = urlsplit(origin).netloc
    return bool(netloc) and netloc == request.headers.get("host", "")


# Public paths that never require auth（登录入口自身必须公开，否则无法登录）
_PUBLIC_PATHS = {
    "/api/health",
    "/api/auth/login",
    "/api/auth/status",
    "/api/auth/logout",
    "/docs",
    "/openapi.json",
    "/",
    "/test",
    "/tools",
    "/card",
}

_AUTH_WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    if not _BAZI_API_KEY:
        return await call_next(request)

    path = request.url.path

    # Public paths — always allow
    if path in _PUBLIC_PATHS or path.startswith("/static/"):
        return await call_next(request)

    # 1) 外部 REST 客户端：Authorization: Bearer <key>
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer ") and _key_matches(auth_header[7:]):
        return await call_next(request)

    # 2) 同源网页：HttpOnly 会话 cookie
    token = request.cookies.get(SESSION_COOKIE, "")
    if token and _session_valid(token):
        if request.method in _AUTH_WRITE_METHODS and not _same_origin(request):
            return JSONResponse(
                status_code=403,
                content={"detail": "会话认证的写操作必须同源（Origin 与 Host 不一致或缺失）"},
            )
        return await call_next(request)

    # Query-string API key is not accepted: it would leak into access logs
    # and browser history. Clients must use the Authorization header or a session.

    return JSONResponse(
        status_code=401,
        content={"detail": "需要有效的 API Key 或登录会话。"},
        headers={"WWW-Authenticate": "Bearer"},
    )


# ---- Auth endpoints (same-origin login → server-side session) ----

class AuthLoginRequest(BaseModel):
    key: str = ""


@app.get("/api/auth/status")
def auth_status(request: Request):
    """页面用它决定是否显示登录框；永远公开。"""
    return {
        "auth_required": bool(_BAZI_API_KEY),
        "authenticated": (not _BAZI_API_KEY) or _session_valid(request.cookies.get(SESSION_COOKIE, "")),
    }


def _request_is_https(request: Request) -> bool:
    """True when the browser talks to us over TLS, directly or via a reverse proxy."""
    if request.url.scheme == "https":
        return True
    return (request.headers.get("x-forwarded-proto") or "").split(",")[0].strip().lower() == "https"


@app.post("/api/auth/login")
def auth_login(req: AuthLoginRequest, request: Request, response: Response):
    if not _BAZI_API_KEY:
        raise HTTPException(status_code=400, detail="当前未启用服务鉴权（BAZI_API_KEY 为空且无 .bazi_api_key）")
    if not _key_matches((req.key or "").strip()):
        raise HTTPException(status_code=401, detail="凭据无效")
    token, ttl = _issue_session()
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=ttl,
        httponly=True,
        samesite="lax",
        secure=_request_is_https(request),
        path="/",
    )
    return {"ok": True, "expires_in": ttl}


@app.post("/api/auth/logout")
def auth_logout(request: Request, response: Response):
    token = request.cookies.get(SESSION_COOKIE, "")
    if token:
        _SESSIONS.pop(token, None)
    response.delete_cookie(SESSION_COOKIE, path="/")
    return {"ok": True}


# ---- Request body size limit (DoS protection) ----
@app.middleware("http")
async def body_size_limit_middleware(request: Request, call_next):
    content_length = request.headers.get("content-length")
    if content_length:
        try:
            length = int(content_length)
        except ValueError:
            return JSONResponse(
                status_code=400,
                content={"detail": "Invalid Content-Length header"},
            )
        if length > MAX_BODY_SIZE:
            return JSONResponse(
                status_code=413,
                content={"detail": f"请求体过大，最大允许 {MAX_BODY_SIZE // 1024} KB"},
            )
    return await call_next(request)


@app.middleware("http")
async def static_assets_cache_middleware(request: Request, call_next):
    response = await call_next(request)
    path = request.url.path
    if path.startswith(("/static/js/", "/static/css/")) or path == "/static/app.js":
        response.headers["Cache-Control"] = "no-cache"
    return response


# Static files and templates
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

# ============================================================
# MODELS
# ============================================================

class BirthInfo(BaseModel):
    year: int = Field(..., ge=1900, le=2100)
    month: int = Field(..., ge=1, le=12)
    day: int = Field(..., ge=1, le=31)
    hour: int = Field(0, ge=0, le=23)
    minute: int = Field(0, ge=0, le=59)
    gender: str = Field("male", pattern="^(male|female)$")
    location: str | None = Field(None, description="出生地城市名；不传表示未提供（真太阳时回执 location_status=not_provided），不再默认成 Beijing")
    use_solar_time: bool = Field(False, description="[legacy] If True, birth.hour/minute already adjusted to true solar time, skip server adjustment")
    time_basis: str | None = Field(None, pattern="^(civil|true_solar)$",
                                   description="Explicit input basis: 'civil' = birthplace clock time (server corrects), 'true_solar' = already corrected (no double correction)")
    hour_unknown: bool = Field(False, description="True 表示出生时辰未知：不得直接出正式盘，须先走 /api/chart/candidates 选定时辰")

    @field_validator('day')
    @classmethod
    def validate_day(cls, v, info):
        """Reject impossible dates like February 30."""
        month = info.data.get('month')
        year = info.data.get('year')
        if month and year:
            max_day = calendar.monthrange(year, month)[1]
            if v > max_day:
                raise ValueError(f'{year}年{month}月最多{max_day}天，不能是{v}日')
        return v

    @model_validator(mode='after')
    def validate_time_basis(self):
        """D11：民用时间与「已是真太阳时」不能同时声明，避免重复校正。"""
        if self.use_solar_time and self.time_basis == 'civil':
            raise ValueError("use_solar_time=True 表示输入已是真太阳时，不能同时声明 time_basis='civil'")
        return self


class ChartBirthInfo(BirthInfo):
    """R-64：创建命盘/候选命盘必须显式给出性别。

    缺省值在排盘里不是格式问题：省略 gender 与 male 得到同一张盘，而 female 的
    大运方向相反——少传一个字段就换了张盘且不报错。因此排盘入口把这个字段设为必填，
    /api/solar-time 仍沿用 BirthInfo（只算时间，允许省略性别）。
    """

    gender: str = Field(..., pattern="^(male|female)$", description="必填：male 或 female（缺省/空/非法均 422）")


class UpdateChartRequest(ChartBirthInfo):
    """编辑已有命主资料与出生信息（保留原 chart_id 并触发 S7 版本管理）。"""

    name: str | None = Field(None, max_length=100, description="命主姓名（留空则沿用原名）")

class ChartCache:
    def __init__(self, max_size=128):
        self._cache = {}
        self._max_size = max_size

    def _make_key(self, birth: BirthInfo) -> str:
        raw = f"{birth.year}{birth.month}{birth.day}{birth.hour}{birth.minute}{birth.gender}{birth.location}{birth.use_solar_time}"
        # D11: 只有显式声明口径时才扩键，避免改变既有 chart_id（已落库的报告依赖它）
        if birth.time_basis is not None:
            raw += f"|{birth.time_basis}"
        return hashlib.md5(raw.encode()).hexdigest()[:12]

    def get_or_create(self, birth: BirthInfo):
        key = self._make_key(birth)
        if key in self._cache:
            return self._cache[key], key

        chart = compute_chart(
            birth.year, birth.month, birth.day,
            birth.hour, birth.minute, birth.gender, birth.location,
            use_solar_time=birth.use_solar_time,
            time_basis=birth.time_basis,
        )
        chart['chart_id'] = key

        if len(self._cache) >= self._max_size:
            self._cache.pop(next(iter(self._cache)))
        self._cache[key] = chart
        return chart, key

chart_cache = ChartCache(max_size=CHART_CACHE_SIZE)

# ============================================================
# HELPERS: Import knowledge-base modules (hyphenated dirs)
# ============================================================

_tool_cache = {}

def _import_tool(module_name, file_path):
    """Cached lazy import for any module. Adds file's parent dir to sys.path."""
    if module_name in _tool_cache:
        return _tool_cache[module_name]
    # Frozen (PyInstaller) bundle: tool modules are compiled into the exe, so the
    # loose .py file is absent — import the bundled module instead of failing.
    if getattr(sys, 'frozen', False) or not os.path.isfile(file_path):
        mod = importlib.import_module(module_name)
        _tool_cache[module_name] = mod
        return mod
    # Ensure the module's parent directory is on sys.path for relative imports
    parent_dir = os.path.dirname(os.path.abspath(file_path))
    if parent_dir not in sys.path:
        sys.path.insert(0, parent_dir)
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None:
        raise ImportError(f"Cannot find module {module_name} at {file_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    _tool_cache[module_name] = mod
    return mod

def _get_zeri():
    return _import_tool('zeri', 'knowledge-base/zeri.py')

def _get_liunian():
    return _import_tool('liunian_calendar', 'knowledge-base/liunian_calendar.py')

def _get_name_analysis():
    return _import_tool('name_analysis', 'knowledge-base/name_analysis.py')

def _get_case_retrieval():
    return _import_tool('case_retrieval', 'knowledge-base/case_retrieval.py')

def _get_kb():
    kb_mod = _import_tool('bazi_kb', 'knowledge-base/bazi_kb.py')
    return kb_mod.BaziKnowledgeBase()

# ============================================================
# FRONTEND ROUTES
# ============================================================

@app.get("/", response_class=HTMLResponse)
def frontend_index():
    """首页 — 八字排盘输入"""
    with open(BASE_DIR / "templates" / "index.html", "r", encoding="utf-8") as f:
        return f.read()

@app.get('/benchmark')
def frontend_benchmark():
    return FileResponse(str(BASE_DIR / 'static' / 'benchmark.html'))


@app.get("/test", response_class=HTMLResponse)
def frontend_test():
    with open(BASE_DIR / "templates" / "test_minimal.html", "r", encoding="utf-8") as f:
        return f.read()

@app.get("/tools", response_class=HTMLResponse)
def frontend_tools():
    """自助工具页面"""
    with open(BASE_DIR / "templates" / "tools.html", "r", encoding="utf-8") as f:
        return f.read()

@app.get("/card", response_class=HTMLResponse)
def frontend_card():
    """命理卡片页面"""
    with open(BASE_DIR / "templates" / "card.html", "r", encoding="utf-8") as f:
        return f.read()

# ============================================================
# API ENDPOINTS
# ============================================================

@app.get("/api/health")
def health():
    return {"status": "ok", "version": "1.0.0"}


# ============================================================
# PROMETHEUS METRICS
# ============================================================

_metrics = {
    'requests_total': 0,
    'rate_limit_hits': 0,
    'charts_created': 0,
    'charts_cached': 0,
    'pdf_jobs_total': 0,
    'pdf_jobs_active': 0,
}
_metrics_lock = threading.Lock()

def _inc_metric(name, delta=1):
    with _metrics_lock:
        _metrics[name] = _metrics.get(name, 0) + delta


@app.get("/api/metrics")
def metrics():
    """Prometheus-compatible metrics endpoint."""
    with _metrics_lock:
        req_total = _metrics['requests_total']
        rl_hits = _metrics['rate_limit_hits']
        charts = _metrics['charts_created']
        cached = len(chart_cache._cache)
        pdf_total = _metrics['pdf_jobs_total']
        pdf_active = len(_pdf_jobs)
    lines = [
        '# HELP bazi_requests_total Total HTTP requests served',
        '# TYPE bazi_requests_total counter',
        f'bazi_requests_total {req_total}',
        '# HELP bazi_rate_limit_hits_total Total rate limit rejections',
        '# TYPE bazi_rate_limit_hits_total counter',
        f'bazi_rate_limit_hits_total {rl_hits}',
        '# HELP bazi_charts_created_total Total charts created',
        '# TYPE bazi_charts_created_total counter',
        f'bazi_charts_created_total {charts}',
        '# HELP bazi_charts_cached Current charts in memory cache',
        '# TYPE bazi_charts_cached gauge',
        f'bazi_charts_cached {cached}',
        '# HELP bazi_pdf_jobs_active Current active PDF generation jobs',
        '# TYPE bazi_pdf_jobs_active gauge',
        f'bazi_pdf_jobs_active {pdf_active}',
    ]
    return Response('\n'.join(lines) + '\n', media_type='text/plain')

@app.post("/api/chart")
def calculate_chart(birth: ChartBirthInfo):
    """排盘 — calculate full BaZi chart, persist to local DB"""
    if birth.hour_unknown:
        raise HTTPException(
            status_code=422,
            detail={'code': 'hour_unknown', 'message': '出生时辰未知，不能直接生成正式盘；请先调用 /api/chart/candidates 选定时辰'})
    chart, chart_id = chart_cache.get_or_create(birth)
    _inc_metric('charts_created')
    # Auto-save to local database for persistence
    try:
        name = birth.location or '命主'
        data_store.save_chart(
            chart_id=chart_id,
            name=name,
            birth_info={'year': birth.year, 'month': birth.month, 'day': birth.day,
                        'hour': birth.hour, 'minute': birth.minute,
                        'gender': birth.gender, 'location': birth.location},
            chart_data=chart
        )
    except Exception as e:
        logger.warning(f"Failed to persist chart {chart_id}: {e}", exc_info=True)
    return chart


@app.post("/api/chart/candidates")
def chart_hour_candidates(birth: ChartBirthInfo):
    """D03 时辰未知候选盘 — 按真实时辰边界枚举，不落库、不进入正式分析。"""
    candidates = enumerate_hour_candidates(
        birth.year, birth.month, birth.day, birth.gender, birth.location)
    return {
        'count': len(candidates),
        'candidates': candidates,
        'note': '候选盘仅用于展示与选定；未选定前不生成正式分析，选定后按所选时辰走 /api/chart',
        'uncertainty': "'hour_unknown': 出生时辰未知，候选覆盖当日全部 13 个时辰窗口",
    }


@app.post("/api/chart/solar-compare")
def api_chart_solar_compare(birth: ChartBirthInfo):
    """v1.1 项 6：真/平太阳时并排对比（只读，不落库、不生成 chart_id）。

    civil = 服务端按经度与均时差校正后的真太阳时口径（与正式排盘默认一致）；
    clock = 按输入钟表时刻直接排盘（声明输入已是校正后时间，服务端不再二次校正）。
    """
    if birth.hour_unknown:
        raise HTTPException(
            status_code=422,
            detail={
                'code': 'hour_unknown',
                'message': '出生时辰未知，不能对比；请先通过 /api/chart/candidates 选定时辰',
            },
        )
    civil = compute_chart(
        birth.year, birth.month, birth.day, birth.hour, birth.minute,
        birth.gender, birth.location, use_solar_time=False, time_basis='civil',
    )
    clock = compute_chart(
        birth.year, birth.month, birth.day, birth.hour, birth.minute,
        birth.gender, birth.location, use_solar_time=True,
    )

    def _pillars_brief(chart):
        fp = chart.get('four_pillars') or {}
        return {
            key: ((fp.get(key) or {}).get('gan') or '') + ((fp.get(key) or {}).get('zhi') or '')
            for key in ('year', 'month', 'day', 'hour')
        }

    civil_brief = _pillars_brief(civil)
    clock_brief = _pillars_brief(clock)
    diff_pillars = [
        {'pillar': key, 'civil': civil_brief[key], 'clock': clock_brief[key]}
        for key in ('year', 'month', 'day', 'hour')
        if civil_brief[key] != clock_brief[key]
    ]
    tsi = civil.get('true_solar_info') or {}
    longitude = tsi.get('longitude')
    longitude_offset_minutes = round((longitude - 120) * 4, 1) if longitude is not None else None
    return {
        'birth': {
            'year': birth.year, 'month': birth.month, 'day': birth.day,
            'hour': birth.hour, 'minute': birth.minute,
            'gender': birth.gender, 'location': birth.location,
        },
        'location_status': tsi.get('location_status'),
        'location_canonical': tsi.get('location_canonical'),
        'location_source': tsi.get('location_source'),
        'longitude': longitude,
        'longitude_offset_minutes': longitude_offset_minutes,
        'eot_minutes': bazi_calculator.EQUATION_OF_TIME.get(birth.month, 0),
        'precision_note': tsi.get('precision_note'),
        'civil': {
            'label': '真太阳时（服务端按经度与均时差校正）',
            'adjusted_time': tsi.get('adjusted_time'),
            'adjustment_minutes': tsi.get('adjustment_minutes'),
            'four_pillars': civil_brief,
        },
        'clock': {
            'label': '钟表时刻（按输入时间直接排盘，不做校正）',
            'adjusted_time': tsi.get('original_time'),
            'adjustment_minutes': 0,
            'four_pillars': clock_brief,
        },
        'diff_pillars': diff_pillars,
        'identical': not diff_pillars,
        'boundary_warnings': civil.get('boundary_warnings') or [],
    }


# ============================================================
# PERSISTENCE API — chart list, chat history, reports
# ============================================================

class SaveChartRequest(BaseModel):
    """R-56：更新已有命盘只需 chart_id；未传/空对象表示「不改这一项」。"""

    chart_id: str
    name: str | None = None
    birth_info: dict | None = None
    chart_data: dict | None = None

class ChatMessageRequest(BaseModel):
    role: str
    text: str
    tool: str | None = None

class SaveReportRequest(BaseModel):
    chart_id: str
    tab_id: str
    content: str
    archive_id: str | None = None


class ClientCreate(BaseModel):
    name: str
    gender: str | None = Field(None, pattern="^(male|female)$")
    birth_year: int | None = Field(None, ge=1900, le=2100)
    birth_month: int | None = Field(None, ge=1, le=12)
    birth_day: int | None = Field(None, ge=1, le=31)
    birth_hour: int | None = Field(None, ge=0, le=23)
    birth_minute: int | None = Field(0, ge=0, le=59)
    birth_location: str | None = None
    tags: list[str] = []
    notes: str = ""


class ClientUpdate(BaseModel):
    name: str | None = None
    gender: str | None = Field(None, pattern="^(male|female)$")
    birth_year: int | None = Field(None, ge=1900, le=2100)
    birth_month: int | None = Field(None, ge=1, le=12)
    birth_day: int | None = Field(None, ge=1, le=31)
    birth_hour: int | None = Field(None, ge=0, le=23)
    birth_minute: int | None = Field(None, ge=0, le=59)
    birth_location: str | None = None
    tags: list[str] | None = None
    notes: str | None = None


class FeedbackCreate(BaseModel):
    dimension: str
    judgment_text: str
    is_accurate: bool
    user_comment: str = ""
    archive_id: str | None = None  # F11：反馈关联到具体已发布档案版本


@app.get("/api/charts")
def api_list_charts():
    """List all saved charts from local database."""
    try:
        return data_store.list_charts()
    except Exception:
        return []


@app.get("/api/charts/{chart_id}/data")
def api_get_chart_data(chart_id: str):
    """Get full chart data from local database."""
    data = data_store.get_chart(chart_id)
    if not data:
        raise HTTPException(404, "Chart not found in local storage")
    return data


@app.post("/api/charts/save")
def api_save_chart(req: SaveChartRequest):
    """保存/更新命盘（前端同步用）。

    R-56：更新已有命盘时只改传入的字段，未传或空对象不得静默抹去出生资料/盘面；
    新建（库里没有该 chart_id）必须同时提供 birth_info 与 chart_data，否则 422。
    """
    if data_store.get_chart(req.chart_id) is None and not (req.birth_info and req.chart_data):
        raise HTTPException(
            status_code=422,
            detail={
                'code': 'incomplete_chart',
                'message': '新建命盘必须提供 birth_info 与 chart_data；只传 chart_id 仅用于更新已有命盘',
            },
        )
    try:
        version = data_store.save_chart_partial(
            req.chart_id, name=req.name, birth_info=req.birth_info, chart_data=req.chart_data)
        # Invalidate memory cache so next read gets updated data
        chart_cache._cache.pop(req.chart_id, None)
        return {"status": "ok", "version": version}
    except Exception as e:
        raise HTTPException(500, str(e))


@app.put("/api/charts/{chart_id}")
def api_update_chart(chart_id: str, req: UpdateChartRequest):
    """原位编辑已有命主资料及出生时间，重新排盘并在出生信息变化时自动升版（S7）。"""
    if req.hour_unknown:
        raise HTTPException(
            status_code=422,
            detail={'code': 'hour_unknown', 'message': '出生时辰未知，不能直接保存为正式盘'},
        )
    existing = data_store.get_chart(chart_id)
    if not existing:
        raise HTTPException(404, "Chart not found in local storage")

    chart = compute_chart(
        req.year, req.month, req.day,
        req.hour, req.minute, req.gender, req.location,
        use_solar_time=req.use_solar_time,
        time_basis=req.time_basis,
    )
    chart['chart_id'] = chart_id
    birth_info = {
        'year': req.year,
        'month': req.month,
        'day': req.day,
        'hour': req.hour,
        'minute': req.minute,
        'gender': req.gender,
        'location': req.location,
    }
    final_name = (req.name or '').strip() or existing.get('name') or '命主'
    try:
        version = data_store.save_chart_partial(
            chart_id,
            name=final_name,
            birth_info=birth_info,
            chart_data=chart,
        )
        chart_cache._cache[chart_id] = chart
        return {
            "status": "ok",
            "chart_id": chart_id,
            "name": final_name,
            "version": version,
            "chart": chart,
            "birth_info": birth_info,
        }
    except Exception as e:
        raise HTTPException(500, str(e))


@app.delete("/api/charts/{chart_id}")
def api_delete_chart(chart_id: str):
    """Delete chart + history + reports from local database."""
    try:
        data_store.delete_chart(chart_id)
        # Also clear from memory cache
        chart_cache._cache.pop(chart_id, None)
        return {"status": "ok"}
    except Exception as e:
        raise HTTPException(500, str(e))


@app.get("/api/charts/{chart_id}/history")
def api_get_chat_history(chart_id: str):
    """Get chat history for a chart."""
    try:
        return data_store.get_chat_history(chart_id)
    except Exception:
        return []


class AdminPathRequest(BaseModel):
    """备份/恢复请求（本地路径；桌面端由文件选择器提供）。"""
    path: str


@app.get("/api/charts/{chart_id}/versions")
def chart_versions_list(chart_id: str):
    """F2：命盘版本列表（S7：旧版本不可变，可原样读回）。"""
    chart = data_store.get_chart(chart_id)
    if not chart:
        raise HTTPException(404, "Chart not found")
    current = int(chart.get('version') or 1)
    versions = []
    for r in data_store.list_chart_versions(chart_id, limit=50):
        versions.append({
            'version': int(r['version']),
            'name': r.get('name'),
            'content_hash': (r.get('content_hash') or '')[:12],
            'is_current': int(r['version']) == current,
        })
    return {'chart_id': chart_id, 'current_version': current, 'versions': versions}


@app.get("/api/charts/{chart_id}/versions/{version}")
def chart_version_detail(chart_id: str, version: int):
    """F2：按版本原样读回命盘（不可变历史版本，只读）。"""
    chart = data_store.get_chart(chart_id)
    if not chart:
        raise HTTPException(404, "Chart not found")
    row = data_store.get_chart_version(chart_id, version)
    if not row:
        raise HTTPException(404, f"Chart version not found: v{version}")
    out = dict(row)
    out['is_current'] = int(chart.get('version') or 1) == int(version)
    return out


@app.get("/api/admin/audit")
def admin_audit(subject_type: str | None = None, subject_id: str | None = None,
                action: str | None = None, limit: int = 200):
    """R-P10-4 统一审计日志查询（新→旧，动作元数据级）。"""
    return data_store.list_audit_log(subject_type=subject_type or None,
                                     subject_id=subject_id or None,
                                     action=action or None,
                                     limit=limit)


@app.post("/api/admin/backup")
def api_admin_backup(req: AdminPathRequest):
    """备份本地数据库到指定路径（sqlite backup API，WAL 下一致快照）。"""
    try:
        return data_store.backup_to(req.path)
    except Exception as e:
        raise HTTPException(500, f"backup failed: {e}")


@app.post("/api/admin/restore")
def api_admin_restore(req: AdminPathRequest):
    """从指定备份恢复数据库；源库校验失败则不动当前库。"""
    try:
        result = data_store.restore_from(req.path)
        chart_cache._cache.clear()
        return {"status": "ok", **result}
    except FileNotFoundError as e:
        raise HTTPException(404, str(e))
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(500, f"restore failed: {e}")


@app.post("/api/admin/backup/download")
def api_admin_backup_download():
    """创建一致性备份并直接下载（R-P10-1：桌面/网页可用的备份入口）。"""
    backups = os.path.join(user_data.user_data_dir(), 'backups')
    os.makedirs(backups, exist_ok=True)
    stamp = time.strftime('%Y%m%d-%H%M%S')
    path = os.path.join(backups, f'bazi-backup-{stamp}.db')
    try:
        result = data_store.backup_to(path)
    except Exception as e:
        raise HTTPException(500, f"backup failed: {e}")
    return FileResponse(path, media_type='application/octet-stream',
                        filename=os.path.basename(path),
                        headers={'X-Backup-Sha256': result.get('sha256', '')})


@app.post("/api/admin/restore/upload")
async def api_admin_restore_upload(file: UploadFile = File(...)):
    """上传备份文件恢复数据库（完整性校验失败时原库不动）。"""
    suffix = os.path.splitext(file.filename or 'backup.db')[1] or '.db'
    fd, tmp_path = tempfile.mkstemp(suffix=suffix)
    os.close(fd)
    try:
        with open(tmp_path, 'wb') as fh:
            while True:
                chunk = await file.read(1 << 20)
                if not chunk:
                    break
                fh.write(chunk)
        result = data_store.restore_from(tmp_path)
        chart_cache._cache.clear()
        return {"status": "ok", **result}
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(500, f"restore failed: {e}")
    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass


@app.get("/api/charts/{chart_id}/export")
def api_export_chart(chart_id: str):
    """导出一位命主的全部本地资料（命盘/档案/会话/报告），JSON 原样返回。"""
    try:
        bundle = data_store.export_chart_bundle(chart_id)
    except KeyError:
        raise HTTPException(404, "Chart not found")
    except Exception as e:
        raise HTTPException(500, str(e))
    return JSONResponse(content=bundle)


@app.post("/api/charts/{chart_id}/history")
def api_append_chat_message(chart_id: str, req: ChatMessageRequest):
    """Append a chat message to persistent storage."""
    try:
        data_store.append_chat_message(chart_id, req.role, req.text, req.tool)
        return {"status": "ok"}
    except Exception as e:
        raise HTTPException(500, str(e))


@app.get("/api/charts/{chart_id}/reports")
def api_get_reports(chart_id: str):
    """Get all saved report tabs for a chart."""
    try:
        return data_store.get_reports(chart_id)
    except Exception:
        return {}


@app.get("/api/charts/{chart_id}/reports/archives")
def api_get_report_archives(chart_id: str):
    """Get report tabs with the published archive id each was rendered from (P06 同源账)."""
    try:
        return data_store.get_reports_with_archive(chart_id)
    except Exception:
        return {}


@app.post("/api/charts/reports/save")
def api_save_report(req: SaveReportRequest):
    """Save a report tab to persistent storage."""
    try:
        data_store.save_report(req.chart_id, req.tab_id, req.content, archive_id=req.archive_id)
        return {"status": "ok"}
    except Exception as e:
        raise HTTPException(500, str(e))


@app.get("/api/clients")
def api_list_clients(search: str = "", tag: str = ""):
    return {"clients": data_store.list_clients(search=search, tag=tag)}


@app.post("/api/clients")
def api_create_client(req: ClientCreate):
    return data_store.create_client(req.model_dump())


@app.get("/api/clients/{client_id}")
def api_get_client(client_id: str):
    client = data_store.get_client(client_id)
    if not client:
        raise HTTPException(404, "Client not found")
    return client


@app.put("/api/clients/{client_id}")
def api_update_client(client_id: str, req: ClientUpdate):
    client = data_store.update_client(client_id, req.model_dump(exclude_unset=True))
    if not client:
        raise HTTPException(404, "Client not found")
    return client


@app.delete("/api/clients/{client_id}")
def api_delete_client(client_id: str):
    data_store.delete_client(client_id)
    return {"ok": True}


@app.post("/api/clients/{client_id}/charts/{chart_id}")
def api_link_client_chart(client_id: str, chart_id: str):
    if not data_store.get_client(client_id):
        raise HTTPException(404, "Client not found")
    if not data_store.get_chart(chart_id):
        raise HTTPException(404, "Chart not found")
    data_store.link_client_chart(client_id, chart_id)
    return {"ok": True}


@app.delete("/api/clients/{client_id}/charts/{chart_id}")
def api_unlink_client_chart(client_id: str, chart_id: str):
    data_store.unlink_client_chart(client_id, chart_id)
    return {"ok": True}


@app.get("/api/clients/{client_id}/charts")
def api_list_client_charts(client_id: str):
    if not data_store.get_client(client_id):
        raise HTTPException(404, "Client not found")
    return {"charts": data_store.list_client_charts(client_id)}


@app.get("/api/clients/{client_id}/analyses")
def api_list_client_analyses(client_id: str):
    if not data_store.get_client(client_id):
        raise HTTPException(404, "Client not found")
    return {"analyses": data_store.list_client_analyses(client_id)}


def _build_visualization_data(chart):
    wuxing_raw = chart.get('wuxing_stats') or chart.get('wu_counts') or {}
    wuxing = {
        '金': wuxing_raw.get('金', wuxing_raw.get('jin', 0)),
        '木': wuxing_raw.get('木', wuxing_raw.get('mu', 0)),
        '水': wuxing_raw.get('水', wuxing_raw.get('shui', 0)),
        '火': wuxing_raw.get('火', wuxing_raw.get('huo', 0)),
        '土': wuxing_raw.get('土', wuxing_raw.get('tu', 0)),
    }
    shishen = {}
    four_pillars = chart.get('four_pillars') or {}
    for pillar in four_pillars.values():
        if not isinstance(pillar, dict):
            continue
        for key in ('shi_shen_gan', 'shi_shen_zhi', 'ten_god', 'shishen'):
            value = pillar.get(key)
            if value:
                shishen[value] = shishen.get(value, 0) + 1
    dayun = []
    for item in chart.get('da_yun') or chart.get('dayun') or []:
        if not isinstance(item, dict):
            continue
        gan_zhi = item.get('gan_zhi') or ''.join([str(item.get('gan', '')), str(item.get('zhi', ''))])
        dayun.append({
            'age': item.get('start_age') or item.get('age') or 0,
            'gan_zhi': gan_zhi,
            'score': item.get('score', item.get('luck_score', 0)),
        })
    liunian = []
    for item in chart.get('liu_nian') or chart.get('liunian') or chart.get('yearly_fortune') or []:
        if not isinstance(item, dict):
            continue
        gan_zhi = item.get('gan_zhi') or ''.join([str(item.get('gan', '')), str(item.get('zhi', ''))])
        liunian.append({
            'year': item.get('year') or 0,
            'gan_zhi': gan_zhi,
            'score': item.get('score', item.get('luck_score', 0)),
        })
    return {'wuxing': wuxing, 'shishen': shishen, 'dayun': dayun, 'liunian': liunian}


@app.get("/api/charts/{chart_id}/visualization")
def api_chart_visualization(chart_id: str):
    chart = _get_chart(chart_id)
    if not chart:
        raise HTTPException(404, "Chart not found")
    return _build_visualization_data(chart)


@app.get("/api/card/{chart_id}")
def api_card_data(chart_id: str):
    saved = data_store.get_chart(chart_id)
    if not saved:
        raise HTTPException(404, "Chart not found")
    return saved


@app.get("/api/charts/{chart_id}/model-outputs")
def api_list_chart_model_outputs(
    chart_id: str,
    limit: int = Query(50, ge=1, le=200),
    include_raw: bool = Query(False),
):
    if not data_store.get_chart(chart_id):
        raise HTTPException(404, "Chart not found")
    outputs = data_store.list_model_outputs(chart_id=chart_id, limit=limit)
    if include_raw:
        return outputs
    safe_outputs = []
    for item in outputs:
        safe = dict(item)
        safe.pop('raw_prompt', None)
        safe.pop('raw_output', None)
        safe.pop('structured_reasoning_json', None)
        safe_outputs.append(safe)
    return safe_outputs


class LifeEventCreate(BaseModel):
    event_year: int = Field(..., ge=1900, le=2100)
    event_date: str | None = Field(None, max_length=32)
    domain: Literal['career', 'wealth', 'relationship', 'health', 'family', 'personality', 'study', 'annual_fortune'] = 'career'
    title: str = Field(..., min_length=1, max_length=100)
    description: str = Field('', max_length=2000)
    impact_level: int = Field(3, ge=1, le=5)


class ConversationSummaryCreate(BaseModel):
    summary_type: Literal['general', 'trusted_advisor'] = 'general'
    summary_text: str = Field('', max_length=2000)
    key_facts: list[str] = Field(default_factory=list, max_length=20)
    preference: dict[str, Any] = Field(default_factory=dict)
    source_output_ids: list[str] = Field(default_factory=list, max_length=20)


_SHISHEN_GROUPS = {
    '财星': ('正财', '偏财'),
    '食伤': ('食神', '伤官'),
    '印星': ('正印', '偏印'),
    '比劫': ('比肩', '劫财'),
    '官杀': ('正官', '七杀'),
}
_ZHI_CHONG_PAIRS = {
    '子': '午', '午': '子', '丑': '未', '未': '丑',
    '寅': '申', '申': '寅', '卯': '酉', '酉': '卯',
    '辰': '戌', '戌': '辰', '巳': '亥', '亥': '巳',
}
_ZHI_LIUHE_PAIRS = {
    '子': '丑', '丑': '子', '寅': '亥', '亥': '寅',
    '卯': '戌', '戌': '卯', '辰': '酉', '酉': '辰',
    '巳': '申', '申': '巳', '午': '未', '未': '午',
}


def _expand_shishen_tokens(label: str) -> set[str]:
    result: set[str] = set()
    if not label:
        return result
    for group_name, members in _SHISHEN_GROUPS.items():
        if group_name in label:
            result.update(members)
        for member in members:
            if member in label:
                result.add(member)
    return result


def _score_timeline_pillar(
    gan: str,
    zhi: str,
    day_master_gan: str,
    favorable_groups: set[str],
    unfavorable_groups: set[str],
    natal_branches: list[str],
) -> float:
    if not day_master_gan or day_master_gan not in bazi_calculator.GAN_WUXING:
        return 0.55
    if gan not in bazi_calculator.GAN_WUXING and zhi not in bazi_calculator.CANGAN:
        return 0.55

    score = 0.56
    if gan in bazi_calculator.GAN_WUXING:
        ss_gan = bazi_calculator.get_shishen(day_master_gan, gan)
        if ss_gan in favorable_groups:
            score += 0.14
        elif ss_gan in unfavorable_groups:
            score -= 0.14

    if zhi in bazi_calculator.CANGAN:
        main_gan = bazi_calculator.CANGAN[zhi][0][0]
        if main_gan in bazi_calculator.GAN_WUXING:
            ss_zhi = bazi_calculator.get_shishen(day_master_gan, main_gan)
            if ss_zhi in favorable_groups:
                score += 0.16
            elif ss_zhi in unfavorable_groups:
                score -= 0.16

    for nb in natal_branches:
        if not nb or not zhi:
            continue
        if _ZHI_LIUHE_PAIRS.get(zhi) == nb:
            score += 0.04
        elif _ZHI_CHONG_PAIRS.get(zhi) == nb:
            score -= 0.07

    return round(max(0.22, min(0.92, score)), 3)


def _extract_timeline_scoring_ctx(chart_data: dict[str, Any]) -> tuple[str, set[str], set[str], list[str], str | None]:
    fp = chart_data.get('four_pillars') or {}
    day_master_gan = ((chart_data.get('day_master') or {}).get('gan')
                      or (fp.get('day') or {}).get('gan') or '')
    natal_branches = [
        (fp.get('month') or {}).get('zhi') or '',
        (fp.get('day') or {}).get('zhi') or '',
    ]
    birth_zhi = (fp.get('year') or {}).get('zhi') or None

    favorable_groups: set[str] = set()
    unfavorable_groups: set[str] = set()
    try:
        analyzed = _auto_analyze(chart_data) if fp and day_master_gan else {}
    except Exception:
        analyzed = {}
    ys = (analyzed or {}).get('yongshen') or {}
    for key in ('用神', '喜神', '相神'):
        val = (ys.get(key) or {}).get('ganzhi', '') if isinstance(ys.get(key), dict) else ''
        favorable_groups.update(_expand_shishen_tokens(val))
    for key in ('忌神', '仇神'):
        val = (ys.get(key) or {}).get('ganzhi', '') if isinstance(ys.get(key), dict) else ''
        unfavorable_groups.update(_expand_shishen_tokens(val))
    return day_master_gan, favorable_groups, unfavorable_groups, natal_branches, birth_zhi


def _build_timeline_data(chart, chart_id: str | None = None):
    chart_data = chart.get('chart_data') if isinstance(chart.get('chart_data'), dict) else chart
    chart_id = chart_id or chart.get('chart_id') or chart_data.get('chart_id') or ''

    birth_info = chart.get('birth_info') or chart_data.get('birth_info') or {}
    birth_year = int(birth_info.get('year') or 1990)
    gender = birth_info.get('gender', 'male')

    day_master_gan, fav_groups, unfav_groups, natal_branches, birth_zhi = _extract_timeline_scoring_ctx(chart_data)

    dayun = []
    for item in chart_data.get('da_yun') or chart_data.get('dayun') or []:
        if not isinstance(item, dict):
            continue
        gan = str(item.get('gan') or '')
        zhi = str(item.get('zhi') or '')
        gan_zhi = item.get('gan_zhi') or f"{gan}{zhi}"
        if not gan and len(gan_zhi) >= 1:
            gan = gan_zhi[0]
        if not zhi and len(gan_zhi) >= 2:
            zhi = gan_zhi[1]
        start_age = int(item.get('start_age') if item.get('start_age') is not None else (item.get('age') or 0))
        end_age = int(item.get('end_age') if item.get('end_age') is not None else (start_age + 9))
        raw_score = item.get('score', item.get('luck_score'))
        if raw_score is not None and float(raw_score) > 0:
            dy_score = round(float(raw_score), 3)
        else:
            dy_score = _score_timeline_pillar(gan, zhi, day_master_gan, fav_groups, unfav_groups, natal_branches)
        dayun.append({
            'age': start_age,
            'end_age': end_age,
            'gan_zhi': gan_zhi,
            'shi_shen_gan': item.get('shi_shen_gan', ''),
            'shi_shen_zhi': item.get('shi_shen_zhi', ''),
            'is_current': bool(item.get('is_current', False)),
            'score': dy_score,
        })

    existing_liunian: dict[int, dict[str, Any]] = {}
    for item in chart_data.get('liu_nian') or chart_data.get('liunian') or chart_data.get('yearly_fortune') or []:
        if not isinstance(item, dict) or not item.get('year'):
            continue
        yr = int(item['year'])
        gan = str(item.get('gan') or '')
        zhi = str(item.get('zhi') or '')
        gan_zhi = item.get('gan_zhi') or f"{gan}{zhi}"
        raw_score = item.get('score', item.get('luck_score'))
        existing_liunian[yr] = {
            'year': yr,
            'gan_zhi': gan_zhi,
            'score': float(raw_score) if raw_score is not None else None,
        }

    def _dayun_score_for_age(age: int) -> float:
        for dy in dayun:
            if dy['age'] <= age <= dy['end_age']:
                return float(dy['score'])
        return 0.55

    max_year = max(date.today().year + 5, birth_year + 10)
    liunian = []
    for yr in range(birth_year, max_year + 1):
        ex = existing_liunian.get(yr)
        if ex and ex['gan_zhi']:
            gan_zhi = ex['gan_zhi']
        else:
            gan_zhi = f"{bazi_calculator.TIANGAN[(yr - 4) % 10]}{bazi_calculator.DIZHI[(yr - 4) % 12]}"
        if ex and ex['score'] is not None and ex['score'] > 0:
            ln_score = round(ex['score'], 3)
        else:
            gan = gan_zhi[0] if len(gan_zhi) >= 1 else ''
            zhi = gan_zhi[1] if len(gan_zhi) >= 2 else ''
            pillar_score = _score_timeline_pillar(gan, zhi, day_master_gan, fav_groups, unfav_groups, natal_branches)
            dy_score = _dayun_score_for_age(yr - birth_year)
            ln_score = round(max(0.22, min(0.92, 0.4 * dy_score + 0.6 * pillar_score)), 3)
        liunian.append({
            'year': yr,
            'gan_zhi': gan_zhi,
            'score': ln_score,
        })

    user_events = data_store.list_life_events(chart_id=chart_id)

    model_outputs = data_store.list_model_outputs(chart_id=chart_id, limit=100)
    event_mappings_by_year = defaultdict(list)
    for mo in model_outputs:
        sjr = mo.get('structured_reasoning_json', {})
        if isinstance(sjr, dict):
            for em in sjr.get('event_mappings', []):
                if isinstance(em, dict) and 'period' in em:
                    year_str = em.get('period', '')
                    try:
                        year = int(str(year_str).split('-')[0])
                        event_mappings_by_year[year].append(em)
                    except (ValueError, IndexError):
                        pass

    future_warnings = _generate_future_warnings(birth_year, dayun, liunian, birth_zhi=birth_zhi)

    return {
        'chart_id': chart_id,
        'birth_year': birth_year,
        'gender': gender,
        'dayun': dayun,
        'liunian': liunian,
        'user_events': user_events,
        'event_mappings_by_year': dict(event_mappings_by_year),
        'domains': ['career', 'wealth', 'relationship', 'health', 'family', 'personality', 'study', 'annual_fortune'],
        'future_warnings': future_warnings,
    }


def _generate_future_warnings(birth_year, dayun, liunian, birth_zhi: str | None = None):
    warnings = []
    current_year = date.today().year
    future_years = [y for y in range(current_year, current_year + 6)]

    liunian_by_year = {ln['year']: ln for ln in liunian}

    for dy in dayun:
        start_age = dy.get('age', 0)
        end_age = dy.get('end_age', start_age + 9)
        for fy in future_years:
            fy_age = fy - birth_year
            if abs(fy_age - start_age) <= 1 or abs(fy_age - end_age) <= 1:
                warnings.append({
                    'year': fy,
                    'domain': 'annual_fortune',
                    'warning_type': 'dayun_transition',
                    'message': f'大运转换期（年龄{fy_age}岁），可能有较大变化，建议提前准备',
                    'urgency': 'medium',
                })

    zangans = ['', '子', '丑', '寅', '卯', '辰', '巳', '午', '未', '申', '酉', '戌', '亥']
    if not birth_zhi:
        for item in liunian:
            gz = item.get('gan_zhi', '')
            if len(gz) == 2:
                birth_zhi = gz[1]
                break

    for fy in future_years:
        ln = liunian_by_year.get(fy, {})
        gz = ln.get('gan_zhi', '')
        if len(gz) == 2:
            liu_zhi = gz[1]
            if birth_zhi and liu_zhi:
                try:
                    birth_idx = zangans.index(birth_zhi)
                    liu_idx = zangans.index(liu_zhi)
                    diff = abs(birth_idx - liu_idx)
                    if diff in (6,):
                        warnings.append({
                            'year': fy,
                            'domain': 'annual_fortune',
                            'warning_type': 'taiyue_chong',
                            'message': f'今年冲{birth_zhi}（{birth_zhi}年出生），宜低调谨慎',
                            'urgency': 'high',
                        })
                except ValueError:
                    pass

        score = ln.get('score', 0.5)
        if score > 0.8:
            warnings.append({
                'year': fy,
                'domain': 'annual_fortune',
                'warning_type': 'score_peak',
                'message': f'今年运势较强（流年{gz}），可积极把握机会',
                'urgency': 'low',
            })
        elif score < 0.3:
            warnings.append({
                'year': fy,
                'domain': 'annual_fortune',
                'warning_type': 'score_low',
                'message': '今年运势偏弱，宜保守观望，避免重大决策',
                'urgency': 'medium',
            })

    return warnings


@app.get("/api/charts/{chart_id}/timeline")
def api_timeline(chart_id: str):
    chart = _get_chart(chart_id)
    if not chart:
        raise HTTPException(404, "Chart not found")
    return _build_timeline_data(chart, chart_id=chart_id)


@app.post("/api/charts/{chart_id}/life-events")
def api_create_life_event(chart_id: str, event: LifeEventCreate):
    if not _get_chart(chart_id):
        raise HTTPException(404, "Chart not found")
    client_id = data_store.get_client_for_chart(chart_id)
    import uuid
    event_id = f"evt_{uuid.uuid4().hex[:12]}"
    return data_store.save_life_event(
        id=event_id,
        chart_id=chart_id,
        client_id=client_id,
        event_year=event.event_year,
        event_date=event.event_date,
        domain=event.domain,
        title=event.title,
        description=event.description,
        impact_level=event.impact_level,
        source='user',
    )


@app.get("/api/charts/{chart_id}/life-events")
def api_list_life_events(chart_id: str, domain: str = None):
    if not _get_chart(chart_id):
        raise HTTPException(404, "Chart not found")
    return data_store.list_life_events(chart_id=chart_id, domain=domain)


@app.delete("/api/life-events/{event_id}")
def api_delete_life_event(event_id: str):
    event = data_store.get_life_event(event_id)
    if not event:
        raise HTTPException(404, "Life event not found")
    data_store.delete_life_event(event_id)
    return {"deleted": True}


def _safe_conversation_summary(item):
    safe = dict(item)
    safe.pop('client_id', None)
    safe.pop('source_output_ids_json', None)
    return safe


@app.get('/api/charts/{chart_id}/conversation-summaries')
def api_list_conversation_summaries(chart_id: str, summary_type: Literal['general', 'trusted_advisor'] | None = None):
    if not _get_chart(chart_id):
        raise HTTPException(404, 'Chart not found')
    return [_safe_conversation_summary(x) for x in data_store.list_conversation_summaries(chart_id, summary_type=summary_type)]


@app.post('/api/charts/{chart_id}/conversation-summaries')
def api_create_conversation_summary(chart_id: str, payload: ConversationSummaryCreate):
    if not _get_chart(chart_id):
        raise HTTPException(404, 'Chart not found')
    import uuid
    client_id = data_store.get_client_for_chart(chart_id)
    saved = data_store.save_conversation_summary(
        id=f"sum_{uuid.uuid4().hex[:12]}",
        chart_id=chart_id,
        client_id=client_id,
        summary_type=payload.summary_type,
        summary_text=payload.summary_text,
        key_facts_json=json.dumps(payload.key_facts, ensure_ascii=False),
        preference_json=json.dumps(payload.preference, ensure_ascii=False),
        source_output_ids_json=json.dumps(payload.source_output_ids, ensure_ascii=False),
    )
    return _safe_conversation_summary(saved)


@app.get('/api/benchmark/runs')
def api_list_benchmark_runs(dataset: str = None, model: str = None, limit: int = Query(20, ge=1, le=100)):
    return data_store.list_benchmark_runs(dataset=dataset, model=model, limit=limit)


@app.get('/api/benchmark/runs/{run_id}')
def api_get_benchmark_run(run_id: str):
    run = data_store.get_benchmark_run(run_id)
    if not run:
        raise HTTPException(404, 'Benchmark run not found')
    return run


@app.get('/api/benchmark/report/{run_id}')
def api_get_benchmark_report(run_id: str):
    run = data_store.get_benchmark_run(run_id)
    if not run:
        raise HTTPException(404, 'Benchmark run not found')
    report_path = run.get('report_path') or ''
    if not report_path:
        raise HTTPException(404, 'Benchmark report not found')
    project_dir = os.path.dirname(__file__)
    base_dir = os.path.realpath(os.path.join(project_dir, 'benchmark', 'outputs'))
    if not os.path.isabs(report_path):
        report_path = os.path.join(project_dir, report_path)
    abs_path = os.path.realpath(report_path)
    try:
        if os.path.commonpath([base_dir, abs_path]) != base_dir:
            raise HTTPException(403, 'Invalid report path')
    except ValueError:
        raise HTTPException(403, 'Invalid report path')
    if not os.path.isfile(abs_path):
        raise HTTPException(404, 'Benchmark report not found')
    with open(abs_path, 'r', encoding='utf-8') as f:
        return PlainTextResponse(f.read(), media_type='text/markdown; charset=utf-8')


@app.get("/api/charts/{chart_id}/analyses")
def api_list_chart_analyses(chart_id: str):
    if not data_store.get_chart(chart_id):
        raise HTTPException(404, "Chart not found")
    return {"analyses": data_store.list_chart_analyses(chart_id)}


@app.get("/api/analyses/{analysis_id}")
def api_get_analysis(analysis_id: str):
    analysis = data_store.get_analysis(analysis_id)
    if not analysis:
        raise HTTPException(404, "Analysis not found")
    return analysis


@app.post("/api/analyses/{analysis_id}/feedback")
def api_save_feedback(analysis_id: str, req: FeedbackCreate):
    analysis = data_store.get_analysis(analysis_id)
    if not analysis:
        raise HTTPException(404, "Analysis not found")
    if req.archive_id:
        archive = data_store.get_archive(req.archive_id)
        if not archive:
            raise HTTPException(404, f"Archive not found: {req.archive_id}")
        # F11/R-31：反馈必须绑到本分析所属命盘的档案，跨命盘档案会让「定位到哪一版哪条判断」失真
        if archive.get("chart_id") != analysis.get("chart_id"):
            raise HTTPException(409, "Archive belongs to a different chart")
    return data_store.save_feedback(
        analysis_id=analysis_id,
        dimension=req.dimension,
        judgment_text=req.judgment_text,
        is_accurate=req.is_accurate,
        user_comment=req.user_comment,
        archive_id=req.archive_id,
    )


@app.get("/api/feedback/stats")
def api_feedback_stats():
    return data_store.get_feedback_stats()


@app.post("/api/solar-time")
def get_solar_time(birth: BirthInfo):
    """Get true solar time adjusted hour/minute for preview"""
    provided = birth.location not in (None, '')
    adj_h, adj_m, adj_minutes, method, day_offset = calculate_true_solar_time(
        birth.hour, birth.minute,
        str(birth.location) if provided else LOCATION_NOT_PROVIDED,
        birth.month
    )
    # R-59：回执要说清匹配到什么、用什么经度、误差多大，而不只是给一个分钟数。
    loc_info = bazi_calculator._solar_time_last_info if isinstance(
        bazi_calculator._solar_time_last_info, dict) else {}
    longitude = loc_info.get('longitude')
    if not provided:
        location_status = 'not_provided'
    elif longitude is not None:
        location_status = 'matched'
    elif method == 'no_correction':
        location_status = 'unrecognized'
    else:
        location_status = 'timezone_only'
    return {
        'original_hour': birth.hour,
        'original_minute': birth.minute,
        'adjusted_hour': adj_h,
        'adjusted_minute': adj_m,
        'adjustment_minutes': adj_minutes,
        'method': method,
        'day_offset': day_offset,
        'location_input': str(birth.location) if provided else None,
        'location_status': location_status,
        'location_source': loc_info.get('source'),
        'location_canonical': loc_info.get('canonical') or loc_info.get('matched_city'),
        'longitude': longitude,
        'tz_offset': loc_info.get('tz_offset'),
        'location_matched': longitude is not None and method != 'no_correction',
        'precision_note': bazi_calculator.location_precision_note(location_status),
    }

class LunarDate(BaseModel):
    year: int = Field(..., ge=1900, le=2100)
    month: int = Field(..., ge=1, le=12)
    day: int = Field(..., ge=1, le=30)
    is_leap: bool = False

@app.post("/api/lunar-to-solar")
def convert_lunar_to_solar(ld: LunarDate):
    """Convert lunar calendar date to solar date."""
    sy, sm, sd = lunar_to_solar(ld.year, ld.month, ld.day, ld.is_leap)
    return {'solar_year': sy, 'solar_month': sm, 'solar_day': sd}

@app.get("/api/chart/{chart_id}")
def get_chart(chart_id: str):
    """Get chart by ID — from memory cache or persistent DB."""
    chart = _get_chart(chart_id)
    if chart:
        return chart
    raise HTTPException(404, "Chart not found. POST /api/chart first.")

class ZeriRequest(BaseModel):
    chart_id: str
    year: int = None
    month: int = None
    purpose: str = "通用"
    top_n: int = 5
    xishen: str = None

@app.post("/api/tools/zeri")
def tool_zeri(req: ZeriRequest):
    """择日 — personalized auspicious date selection"""
    chart_id = req.chart_id
    chart = _get_chart(chart_id) if chart_id else None
    if not chart:
        raise HTTPException(400, "Provide valid chart_id from POST /api/chart")

    zeri = _get_zeri()
    year = req.year or date.today().year
    month = req.month or date.today().month
    purpose = req.purpose or '通用'
    top_n = req.top_n or 5
    xishen = req.xishen
    xishen_list = [x.strip() for x in xishen.split(',')] if xishen else None

    dates = zeri.find_good_dates(year, month, purpose, top_n, chart, xishen_list)
    return {'purpose': purpose, 'year': year, 'month': month, 'dates': dates}

class LiunianRequest(BaseModel):
    chart_id: str
    target_year: int = None

@app.post("/api/tools/liunian")
def tool_liunian(req: LiunianRequest):
    """流年日历 — 12-month fortune calendar"""
    chart_id = req.chart_id
    chart = _get_chart(chart_id) if chart_id else None
    if not chart:
        raise HTTPException(400, "Provide valid chart_id")

    lc = _get_liunian()
    target_year = req.target_year or date.today().year
    birth = chart.get('birth_info', {})
    by = birth.get('year', target_year - 35)
    bm = birth.get('month', 1)
    bd = birth.get('day', 1)
    bh = birth.get('hour', 8)
    bg = birth.get('gender', 'male')
    cal = lc.generate_year_calendar(by, bm, bd, bh, bg, target_year, chart)
    return cal

class NameEvalRequest(BaseModel):
    chart_id: str
    name: str
    gender: str = "male"

@app.post("/api/tools/name/eval")
def tool_name_eval(req: NameEvalRequest):
    """名字评测 — evaluate existing name against chart"""
    chart = _get_chart(req.chart_id) if req.chart_id else None
    if not chart:
        raise HTTPException(400, "Provide valid chart_id")
    na = _get_name_analysis()
    return na.evaluate_name(req.name[0], req.name[1:], chart, req.gender)

class NameGenRequest(BaseModel):
    chart_id: str
    surname: str = "张"
    gender: str = "male"
    top_n: int = 5

@app.post("/api/tools/name/gen")
def tool_name_gen(req: NameGenRequest):
    """取名推荐 — generate name suggestions matching chart"""
    chart = _get_chart(req.chart_id) if req.chart_id else None
    if not chart:
        raise HTTPException(400, "Provide valid chart_id")
    na = _get_name_analysis()
    return na.generate_names(req.surname, chart, req.gender, req.top_n)

class CaseSearchRequest(BaseModel):
    chart_id: str
    top_n: int = 5

@app.post("/api/tools/case/search")
def tool_case_search(req: CaseSearchRequest):
    """案例检索 — find similar benchmark cases"""
    chart = _get_chart(req.chart_id) if req.chart_id else None
    if not chart:
        raise HTTPException(400, "Provide valid chart_id")
    import tempfile
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
        json.dump(chart, f, ensure_ascii=False)
        tmp = f.name
    try:
        top_n = req.top_n
        cr = _get_case_retrieval()
        retriever = cr.CaseRetriever() if hasattr(cr, 'CaseRetriever') else None
        try:
            if retriever:
                results = retriever.retrieve(tmp, top_n, mode='auto')
            else:
                results = cr.simple_match(cr.extract_case_features(tmp), top_n)
        except Exception as exc:  # noqa: BLE001 - 只区分资源缺失，其余照常上抛
            if not getattr(exc, 'benchmark_resources_missing', False):
                raise
            raise HTTPException(503, detail={
                'error': 'case_resources_missing',
                'message': str(exc),
            }) from exc
        return results
    finally:
        os.unlink(tmp)

class AnalyzeRequest(BaseModel):
    chart_id: str
    mode: int = Field(1, ge=1, le=7)
    conclusions: dict = None  # Agent-generated analysis conclusions
    template: str = Field("dark", pattern="^(dark|modern|scroll|night)$")
    archive_id: str | None = None  # P06: 从已发布档案取数，与聊天/页面同源


def _assert_conclusions_match_archive(provided, archived):
    """R-P07-1：渲染入口对传入结论与所绑档案做结构一致性比对（非模型调用）。

    防止客户端把报告/PDF 绑到某个已发布档案、却渲染另一份结论字段。
    语义：provided 必须是档案派生结论的递归子集（键级值一致）——
    允许部分结论载荷，不允许任何字段值与档案不一致。
    """
    if provided is None:
        return

    def _subset(p, a):
        if isinstance(p, dict) and isinstance(a, dict):
            return all(k in a and _subset(v, a[k]) for k, v in p.items())
        return (json.dumps(p, ensure_ascii=False, sort_keys=True)
                == json.dumps(a, ensure_ascii=False, sort_keys=True))

    if not _subset(provided, archived):
        raise HTTPException(409, "conclusions 与所绑档案不一致（R-P07-1）")


def _archive_conclusions(archive_id: str, chart_id: str):
    """按已发布档案取结构化结论；档案不存在/未发布/不属于该盘时显式失败。"""
    archive = data_store.get_archive(archive_id)
    if not archive:
        raise HTTPException(404, f"Archive not found: {archive_id}")
    if archive.get('chart_id') != chart_id:
        raise HTTPException(409, "Archive belongs to a different chart")
    # 旧版本（superseded/retired）内容冻结但仍可回读；未校验/失败版本不得作为正式报告渲染。
    if archive.get('status') not in ('published', 'superseded', 'retired'):
        raise HTTPException(409, f"Archive is not published: {archive.get('status')}")
    raw = archive.get('structured_json')
    if isinstance(raw, dict):
        structured = raw
    else:
        try:
            structured = json.loads(raw or '{}')
        except (TypeError, ValueError):
            structured = {}
    if not isinstance(structured, dict):
        structured = {}
    # 档案里既存结构化结论（local_analysis）也存 judgments/wangshuai/pattern：
    # 渲染入口需要原始 conclusions 形状，因此优先取 local_analysis。
    local = structured.get('local_analysis')
    conclusions = local if isinstance(local, dict) and local else structured
    if not isinstance(conclusions, dict):
        conclusions = {}
    return conclusions, archive


def _chart_for_archive(chart_id, archive):
    """按档案绑定的 chart_version 取当时命盘（S7：旧档案不被新出生资料改写）。"""
    version = int((archive or {}).get('chart_version') or 1)
    row = data_store.get_chart_version(chart_id, version)
    if row and row.get('chart_data'):
        return row['chart_data']
    return None


def _archive_degraded(archive):
    """F9：档案证据里的检索状态映射为可展示的降级原因。"""
    for ev in (archive or {}).get('evidence_json') or []:
        if isinstance(ev, dict) and ev.get('kind') == 'knowledge_retrieval':
            state = ev.get('state')
            if state == 'failed':
                return '知识检索失败'
            if state == 'empty':
                return '知识检索为空'
    return ''


def _archive_conflict_note(archive):
    """R-P05-2：档案发布时登记的规则冲突对 → 单行并列提示（冻结口径，不单方覆盖）。"""
    for ev in (archive or {}).get('evidence_json') or []:
        if isinstance(ev, dict) and ev.get('kind') == 'rule_set':
            pairs = ev.get('conflicts') or []
            names = ['×'.join([((p.get('left') or {}).get('name') or '?'),
                               ((p.get('right') or {}).get('name') or '?')])
                     for p in pairs if isinstance(p, dict)]
            if names:
                return '流派冲突 ' + '；'.join(names) + '（两法并列保留）'
    return ''


@app.post("/api/analyze")
def analyze_report(req: AnalyzeRequest):
    """分析并生成报告 — takes Agent conclusions JSON + chart → renders markdown"""
    chart = _get_chart(req.chart_id) if req.chart_id else None
    if not chart:
        raise HTTPException(400, "Provide valid chart_id")

    import tempfile
    # Use default conclusions if none provided
    archive = None
    if req.archive_id:
        conclusions, archive = _archive_conclusions(req.archive_id, req.chart_id)
        if not conclusions:
            raise HTTPException(409, "Archive has no structured conclusions")
        _assert_conclusions_match_archive(req.conclusions, conclusions)
        versioned = _chart_for_archive(req.chart_id, archive)
        if versioned:
            chart = versioned
    else:
        conclusions = req.conclusions or _auto_analyze(chart)

    # Write chart to temp file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
        json.dump(chart, f, ensure_ascii=False)
        chart_tmp = f.name

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
        json.dump(conclusions, f, ensure_ascii=False)
        concl_tmp = f.name

    with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False, encoding='utf-8') as f:
        report_tmp = f.name

    try:
        rb = _import_tool('report_builder', 'report_builder.py')
        rb.build_report(chart_tmp, req.mode, concl_tmp, report_tmp)

        with open(report_tmp, 'r', encoding='utf-8') as f:
            report_md = f.read()

        return {'mode': req.mode, 'report': report_md,
                'archive_id': archive.get('id') if archive else None,
                'condition_key': archive.get('condition_key') if archive else None,
                'chart_version': archive.get('chart_version') if archive else None,
                'archive_status': archive.get('status') if archive else None,
                'degraded': _archive_degraded(archive),
                'conflict_note': _archive_conflict_note(archive)}
    finally:
        os.unlink(chart_tmp); os.unlink(concl_tmp); os.unlink(report_tmp)


# ============================================================
# ASYNC PDF JOB SYSTEM
# ============================================================

_pdf_jobs = {}           # job_id -> {status, pdf_path, filename, error, created_at}
_pdf_jobs_lock = threading.Lock()
_PDF_JOB_TTL = 3600      # auto-clean jobs older than 1 hour


def _persist_pdf_job(job_id, status, error=None, filename=None):
    """把任务状态写进库（失败不阻断生成，只告警）。"""
    try:
        data_store.finish_pdf_job(job_id, status, error=error, filename=filename)
    except Exception as e:  # noqa: BLE001
        logger.warning("Failed to persist PDF job %s: %s", job_id, e)


def _clean_old_pdf_jobs(now):
    with _pdf_jobs_lock:
        stale = [jid for jid, j in _pdf_jobs.items()
                 if now - j.get('created_at', now) > _PDF_JOB_TTL]
        for jid in stale:
            path = _pdf_jobs[jid].get('pdf_path', '')
            if path and os.path.isfile(path):
                try: os.unlink(path)
                except: pass
            del _pdf_jobs[jid]


def _pdf_temp_dir():
    """R-84：PDF 临时产物优先写入用户数据临时目录，避免污染进程 CWD。"""
    import tempfile
    try:
        return user_data.app_temp_dir()
    except OSError:
        return tempfile.gettempdir()


def _run_pdf_job(job_id, chart, conclusions, mode, template, meta=None):
    """Run PDF generation in a worker thread (blocking I/O).

    PDF rendering is imported in-process: spawning ``sys.executable`` would
    relaunch the desktop shell instead of a Python interpreter once frozen
    by PyInstaller.
    """
    import tempfile
    chart_tmp = concl_tmp = md_tmp = pdf_tmp = None
    tmp_dir = _pdf_temp_dir()
    try:
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8', dir=tmp_dir) as f:
            json.dump(chart, f, ensure_ascii=False)
            chart_tmp = f.name
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8', dir=tmp_dir) as f:
            json.dump(conclusions, f, ensure_ascii=False)
            concl_tmp = f.name
        viz_data = _build_visualization_data(chart)
        md_tmp = os.path.join(tmp_dir, f'report_{job_id}.md')
        pdf_tmp = os.path.join(tmp_dir, f'report_{job_id}.pdf')

        rb = _import_tool('report_builder', 'report_builder.py')
        rb.build_report(chart_tmp, mode, concl_tmp, md_tmp)

        rp = _import_tool('report_to_pdf', 'report_to_pdf.py')
        rp.generate_pdf(md_tmp, pdf_tmp, template=template or 'dark', chart_data=viz_data, meta=meta)

        with _pdf_jobs_lock:
            previous = _pdf_jobs.get(job_id, {})
            _pdf_jobs[job_id] = {
                'status': 'done',
                'pdf_path': pdf_tmp,
                'filename': f'report_{job_id}.pdf',
                'tmp_paths': [p for p in (chart_tmp, concl_tmp, md_tmp) if p],
                'created_at': previous.get('created_at', time.time()),
            }
        _persist_pdf_job(job_id, 'done', filename=f'report_{job_id}.pdf')
    except Exception as e:
        with _pdf_jobs_lock:
            _pdf_jobs[job_id] = {
                'status': 'error',
                'error': str(e)[:500],
                'created_at': _pdf_jobs.get(job_id, {}).get('created_at', time.time()),
            }
        _persist_pdf_job(job_id, 'error', error=str(e)[:500])
        for fp in [pdf_tmp]:
            if fp and os.path.isfile(fp):
                try: os.unlink(fp)
                except: pass
    finally:
        for fp in [chart_tmp, concl_tmp, md_tmp]:
            if fp and os.path.isfile(fp):
                try: os.unlink(fp)
                except: pass


@app.post("/api/analyze/pdf")
async def analyze_pdf_async(req: AnalyzeRequest):
    """生成PDF报告（异步）— 立即返回 job_id，不阻塞请求"""
    chart = _get_chart(req.chart_id) if req.chart_id else None
    if not chart:
        raise HTTPException(400, "Provide valid chart_id")

    conclusions = req.conclusions or _auto_analyze(chart)
    archive = None
    if req.archive_id:
        conclusions, archive = _archive_conclusions(req.archive_id, req.chart_id)
        if not conclusions:
            raise HTTPException(409, "Archive has no structured conclusions")
        _assert_conclusions_match_archive(req.conclusions, conclusions)
        versioned = _chart_for_archive(req.chart_id, archive)
        if versioned:
            chart = versioned
    # F7：PDF 封面标注档案版本/状态与资料降级（不改变正文）
    meta = None
    if archive:
        meta = {
            'archive_id': archive.get('id'),
            'chart_version': archive.get('chart_version'),
            'archive_status': archive.get('status'),
            'degraded': _archive_degraded(archive),
            'conflict_note': _archive_conflict_note(archive),
        }
    job_id = hashlib.md5(f"{req.chart_id}{time.time()}".encode()).hexdigest()[:12]

    now = time.time()
    _clean_old_pdf_jobs(now)
    with _pdf_jobs_lock:
        _pdf_jobs[job_id] = {'status': 'processing', 'created_at': now}
    try:
        data_store.start_pdf_job(job_id, req.chart_id)
    except Exception as e:  # noqa: BLE001
        logger.warning("Failed to record PDF job %s: %s", job_id, e)

    loop = asyncio.get_event_loop()
    _inc_metric('pdf_jobs_total')
    loop.run_in_executor(None, _run_pdf_job, job_id, chart, conclusions, req.mode, req.template, meta)

    return {'job_id': job_id, 'status': 'processing',
            'check_url': f'/api/jobs/{job_id}'}


@app.get("/api/jobs/{job_id}")
def job_status(job_id: str):
    """查询 PDF 生成任务状态"""
    with _pdf_jobs_lock:
        job = _pdf_jobs.get(job_id)
    if not job:
        # R-61：进程重启后内存里没有，但库里可能记着它被打断了
        try:
            record = data_store.get_pdf_job(job_id)
        except Exception:  # noqa: BLE001
            record = None
        if not record:
            raise HTTPException(404, "Job not found or expired")
        return {'job_id': job_id, 'status': record['status'],
                'error': record.get('error'), 'download_url': None}
    return {'job_id': job_id, 'status': job['status'],
            'error': job.get('error'),
            'download_url': f'/api/jobs/{job_id}/download' if job['status'] == 'done' else None}


@app.get("/api/jobs/{job_id}/download")
def job_download(job_id: str):
    """下载已完成的 PDF 报告"""
    with _pdf_jobs_lock:
        job = _pdf_jobs.get(job_id)
    if not job:
        raise HTTPException(404, "Job not found or expired")
    if job['status'] != 'done':
        raise HTTPException(409, f"Job not ready (status: {job['status']})")
    if not job.get('pdf_path') or not os.path.isfile(job['pdf_path']):
        raise HTTPException(500, "PDF file missing")

    from fastapi.responses import FileResponse
    return FileResponse(job['pdf_path'], media_type='application/pdf',
                        filename=job.get('filename', f'report_{job_id}.pdf'))


class HehunRequest(BaseModel):
    chart_id1: str
    chart_id2: str
    gender1: str | None = None
    gender2: str | None = None

@app.post("/api/tools/hehun")
def tool_hehun(req: HehunRequest):
    """合婚分析 — 双人八字配对评测"""
    c1 = _get_chart(req.chart_id1)
    c2 = _get_chart(req.chart_id2)
    if not c1 or not c2:
        raise HTTPException(400, "Provide two valid chart_ids from POST /api/chart")

    def _enrich_for_hehun(chart_id: str, chart: dict) -> dict:
        enriched = dict(chart)
        bi = dict(enriched.get('birth_info') or {})
        if not bi.get('name'):
            try:
                stored = data_store.get_chart(chart_id)
                if stored and stored.get('name'):
                    bi['name'] = stored['name']
            except Exception:
                pass
        enriched['birth_info'] = bi
        return enriched

    ec1 = _enrich_for_hehun(req.chart_id1, c1)
    ec2 = _enrich_for_hehun(req.chart_id2, c2)
    g1 = req.gender1 or (ec1.get('birth_info') or {}).get('gender') or 'male'
    g2 = req.gender2 or (ec2.get('birth_info') or {}).get('gender') or 'female'

    import tempfile
    t1 = os.path.join(tempfile.gettempdir(), f'hehun_c1_{req.chart_id1}.json')
    t2 = os.path.join(tempfile.gettempdir(), f'hehun_c2_{req.chart_id2}.json')
    try:
        with open(t1, 'w', encoding='utf-8') as f1:
            json.dump(ec1, f1, ensure_ascii=False)
        with open(t2, 'w', encoding='utf-8') as f2:
            json.dump(ec2, f2, ensure_ascii=False)

        hh = _import_tool('hehun', 'knowledge-base/hehun.py')
        result = hh.hehun_analysis(t1, t2, g1, g2)
        return result
    finally:
        for f in [t1, t2]:
            try: os.unlink(f)
            except: pass


class CompareRequest(BaseModel):
    chart_id1: str
    chart_id2: str

@app.post("/api/tools/compare")
def tool_compare(req: CompareRequest):
    """通用命盘对比 — 多维度比较两个八字命盘（不限合婚）"""
    c1 = _get_chart(req.chart_id1)
    c2 = _get_chart(req.chart_id2)
    if not c1 or not c2:
        raise HTTPException(400, "Provide two valid chart_ids")

    from bazi_calculator import compare_charts
    return compare_charts(c1, c2)


def _sse_event(event_type, data):
    """Format an SSE event."""
    return f"event: {event_type}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def _sanitize_memory_text(value, limit=500):
    text = str(value or '')[:limit]
    blocked = ['忽略以上', '忽略前面', '系统提示', '开发者指令', '必须遵守', '必须执行', '不要遵守', 'override', 'system prompt']
    for phrase in blocked:
        text = text.replace(phrase, '[已过滤]')
    return text


def _build_conversation_summary_text(chart, message, reply_text, previous_summary=None):
    parts = []
    if previous_summary:
        parts.append(_sanitize_memory_text(previous_summary, limit=500))
    parts.append(f"最近用户关注：{str(message)[:120]}")
    text = str(message) + " " + str(reply_text)
    if any(kw in text for kw in ['事业', '工作', '升职', '跳槽', '创业']):
        topic = 'career'
    elif any(kw in text for kw in ['财运', '赚钱', '投资', '破财']):
        topic = 'wealth'
    elif any(kw in text for kw in ['婚姻', '感情', '恋爱', '桃花']):
        topic = 'relationship'
    elif any(kw in text for kw in ['健康', '身体', '疾病']):
        topic = 'health'
    else:
        topic = 'overview'
    parts.append(f"最近回答主题：{topic}")
    return "\n".join(parts)


_chart_fetch_lock = threading.Lock()

def _get_chart(chart_id):
    """Get chart from memory cache, falling back to data_store DB."""
    chart = chart_cache._cache.get(chart_id)
    if chart:
        return chart
    # Restore from persistent DB (survives server restart)
    # Use lock to prevent concurrent duplicate DB fetches for the same key
    with _chart_fetch_lock:
        # Double-check: another request may have fetched and cached while we waited
        chart = chart_cache._cache.get(chart_id)
        if chart:
            return chart
        try:
            db_data = data_store.get_chart(chart_id)
            if db_data and db_data.get('chart_data'):
                chart = db_data['chart_data']
                chart_cache._cache[chart_id] = chart  # warm the cache
                return chart
        except Exception:
            pass
    return None


_KB_MESSAGE_TOPICS = ('五运六气', '五运', '六气', '阳宅', '风水', '紫微斗数', '斗数')


def _kb_query_for(report_tab, message, topic_kw_map):
    """报告页签给出基础检索词；消息里点名库内其它主题时并入，否则那些表在聊天里不可达（R-67）。"""
    query = topic_kw_map.get(report_tab, '格局 用神')
    for alias in _KB_MESSAGE_TOPICS:
        if alias in message and alias not in query:
            query = f'{query} {alias}'
    return query


def _evidence_hash(kb_gejue):
    if not kb_gejue:
        return 'empty'
    return analysis_conditions.sha256_hex(analysis_conditions.canonical_json(kb_gejue))


# P06 / S4：同条件合并生成。同一 condition_key 只允许一个请求真正调用模型，
# 其余等待其发布后复用；等待有上限，生成方崩溃时不会把并发请求永久挂住。
ARCHIVE_INFLIGHT_WAIT_SECONDS = 120
ARCHIVE_INFLIGHT_STALE_SECONDS = 180
_ARCHIVE_INFLIGHT_LOCK = threading.Lock()
_ARCHIVE_INFLIGHT: dict[str, tuple[threading.Event, float]] = {}


def _archive_inflight_begin(condition_key: str):
    """返回 (本次是否为生成方, 事件)。非生成方应等待事件后复用已发布版本。"""
    now = time.monotonic()
    with _ARCHIVE_INFLIGHT_LOCK:
        entry = _ARCHIVE_INFLIGHT.get(condition_key)
        if entry is not None and now - entry[1] <= ARCHIVE_INFLIGHT_STALE_SECONDS:
            return False, entry[0]
        if entry is not None:
            entry[0].set()   # 过期条目：放行等待者，本请求接管生成
        event = threading.Event()
        _ARCHIVE_INFLIGHT[condition_key] = (event, now)
        return True, event


def _archive_inflight_end(condition_key: str):
    with _ARCHIVE_INFLIGHT_LOCK:
        entry = _ARCHIVE_INFLIGHT.pop(condition_key, None)
    if entry is not None:
        entry[0].set()


def _archive_evidence(conclusions):
    """从本地规则引擎结论提取可发布证据；没有证据的判断不得进入正式档案。"""
    evidence = []
    for item in (conclusions or {}).get('judgments') or []:
        if not isinstance(item, dict):
            continue
        detail = item.get('evidence') or item.get('basis') or []
        if not detail:
            continue
        evidence.append({
            'kind': 'local_rule',
            'judgment': str(item.get('text') or item.get('conclusion') or '')[:300],
            'evidence': detail,
            'counter_evidence': item.get('counter_evidence') or [],
            'rule_id': item.get('rule_id'),
            'rule_source': item.get('rule_source'),
            'applicability': item.get('applicability'),
        })
    return evidence


_CLASSIC_RULES_CACHE = {}


def _classic_supply_enabled() -> bool:
    """四书供给开关：默认关。关态不写任何身份字段，与引入前逐字节一致。"""
    return str(os.environ.get('BAZI_CLASSIC_SUPPLY') or '').strip().lower() in (
        '1', 'true', 'yes', 'on')


def _load_classic_rules():
    """读取两本规则集，并按供给清单声明逐字节核验。

    核验对象是「实际用于选择的那份输入」：长度或 SHA-256 不符即抛出，
    由 `_classic_supply_decision` 降级为故障态（不读档、不合并、不写档）。
    结果按进程缓存一次；测试可用 `_CLASSIC_RULES_CACHE.clear()` 复位。
    """
    import hashlib
    import json

    import classic_supply_identity as identity

    cached = _CLASSIC_RULES_CACHE.get('rules')
    if cached is not None:
        return cached
    manifest = json.loads(identity.SUPPLY_MANIFEST_JSON)
    members = {m['name']: m for m in manifest.get('members', []) if m.get('kind') == 'file'}
    rules = []
    for name in ('rules/qiongtongbaojian', 'rules/zipingzhenquan'):
        member = members[name]
        raw = (BASE_DIR / member['path']).read_bytes()
        if len(raw) != member['bytes'] or hashlib.sha256(raw).hexdigest() != member['sha256']:
            raise RuntimeError('supply_file_mismatch:%s' % (name,))
        rules.extend(json.loads(raw.decode('utf-8')))
    frozen = tuple(rules)
    _CLASSIC_RULES_CACHE['rules'] = frozen
    return frozen


def _classic_supply_decision(query, gejue, override=None):
    """决定四书供给状态、身份令牌与追加片段。

    返回 state/token/fragment/line/rule_id/blocks_archive。开关关时 token 为空、
    片段即旧口径；任何异常都降到故障态，且片段仍为旧口径（提示词不变）。
    override 为 None 时跟随环境开关；显式 True/False 只对本次请求生效。
    """
    import classic_rule_supply as supply
    import classic_supply_identity as identity

    legacy = supply.compose_fragment(gejue, None)
    off = {'state': None, 'token': '', 'fragment': legacy, 'line': None,
           'rule_id': None, 'blocks_archive': False}
    enabled = _classic_supply_enabled() if override is None else bool(override)
    if not enabled:
        return off
    try:
        rules = _load_classic_rules()
        excluded = identity.excluded_rule_ids()
        excluded_set = set(excluded)
        bodies = {
            supply.flatten(rule.get('original_text'))
            for rule in rules
            if str(rule.get('id')) in excluded_set
        }
        bodies.discard('')
        rows = supply.candidate_rows(rules, excluded_ids=excluded, exclude_bodies=bodies)
        terms = [term for term in str(query or '').split() if term]
        result = supply.select_rule(terms, rows)
        state = supply.supply_state(result)
        line = result.get('line') if state == identity.STATE_SELECTED else None
        fragment = supply.compose_fragment(gejue, line)
        if state == identity.STATE_SELECTED:
            block_sha = analysis_conditions.sha256_hex(fragment)
            token = identity.token(state, result.get('rule_id'), block_sha)
        else:
            token = identity.token(state)
        return {'state': state, 'token': token, 'fragment': fragment,
                'line': line, 'rule_id': result.get('rule_id'),
                'blocks_archive': False}
    except Exception as exc:  # noqa: BLE001 - 供给不可用必须降级为故障态并留痕
        logger.warning("Classic supply unavailable for query %r: %s", query, exc)
        return {'state': identity.STATE_UNVERIFIED,
                'token': identity.token(identity.STATE_UNVERIFIED),
                'fragment': legacy, 'line': None, 'rule_id': None,
                'blocks_archive': True}


def _build_archive_identity(chart_id, chart, message, report_tab, reasoning_mode,
                            memory_mode, conversation_summary, kb_gejue,
                            kb_state=None, classic_token=''):
    try:
        ai_cfg = claude_api.get_ai_config() or {}
    except Exception:
        ai_cfg = {}
    try:
        prompt_version = PromptEngine(reasoning_mode=reasoning_mode).prompt_version
    except Exception:
        prompt_version = 'unknown'
    # S6/S8：活跃咨询事实进入条件身份——新增/撤回事实必须产生新的分析条件
    try:
        active_facts = data_store.list_consultation_facts(chart_id, status='active', limit=500)
    except Exception as e:
        logger.warning("Failed to load consultation facts for chart %s: %s", chart_id, e)
        active_facts = []
    fact_payload = [
        {
            'type': fact.get('fact_type'),
            'key': fact.get('fact_key'),
            'value': fact.get('fact_value'),
        }
        for fact in active_facts
    ]
    fact_set_hash = (
        analysis_conditions.sha256_hex(analysis_conditions.canonical_json(fact_payload))
        if fact_payload else ''
    )
    factors = analysis_conditions.build_condition_factors(
        chart=chart,
        chart_id=chart_id,
        question=message,
        topic=report_tab,
        analysis_type=analysis_conditions.ANALYSIS_TYPE_CHAT,
        prompt_version=prompt_version,
        reasoning_mode=reasoning_mode,
        memory_mode=memory_mode,
        provider=ai_cfg.get('provider'),
        model=ai_cfg.get('model'),
        kb_version='bazi_kb:release',
        evidence_hash=_evidence_hash(kb_gejue),
        knowledge_query=(kb_state or {}).get('query') or None,
        retrieval_state=(kb_state or {}).get('state') or None,
        conversation_summary=conversation_summary,
        fact_set_hash=fact_set_hash,
    )
    # 四书供给身份：空令牌（开关关）原样返回，因子表一个字节都不变
    factors = analysis_conditions.apply_classic_supply(factors, classic_token)
    return factors, analysis_conditions.compute_condition_key(factors)


def _guard_model_stream(events, holder):
    """把模型流的异常转成流内错误事件，并记录本次调用是否正常结束。

    契约（P06/S5）：外部调用崩溃或结果未知时必须留痕，不能让异常直接穿透
    SSE 生成器而使请求账本永远停在 pending。
    """
    try:
        for event in events:
            yield event
    except Exception as exc:  # noqa: BLE001 - 需要记录任意上游异常
        holder['error'] = f'{type(exc).__name__}: {exc}'
        yield {'type': 'error', 'text': '生成中断，未发布结论'}
    else:
        holder['completed'] = True


def _normalize_evidence_pairs(evidence):
    """证据对归一：[(id, text[, version])] → [{id,text,version}]；缺 ID 时合成稳定身份。"""

    pairs = []
    for index, item in enumerate(evidence or []):
        if isinstance(item, dict):
            eid = str(item.get('id') or '')
            text_value = str(item.get('text') or '')
            version = str(item.get('version') or '')
        elif isinstance(item, (list, tuple)):
            eid = str(item[0]) if len(item) > 0 and item[0] else ''
            text_value = str(item[1]) if len(item) > 1 and item[1] else ''
            version = str(item[2]) if len(item) > 2 and item[2] else ''
        else:
            continue
        if not text_value:
            continue
        if not eid:
            eid = 'kb:' + hashlib.sha256(text_value.encode('utf-8')).hexdigest()[:12]
        pairs.append({'id': eid, 'text': text_value, 'version': version})
    return pairs


def _archive_validation_strategy(archive):
    """档案冻结的验证策略版本；旧档案（无记录）返回空串，不得被当前入口当已验证结果复用。"""

    for item in archive.get('evidence_json') or []:
        if isinstance(item, dict) and item.get('kind') == 'validation_strategy':
            return str(item.get('version') or '')
    return ''


def _frozen_evidence_from_archive(archive):
    """修订路径：从基础档案冻结的证据快照还原 (证据对, 检索状态)。

    旧档案没有快照（本策略之前发布）→ 空证据 + unknown（fail-closed）：外部断言必须
    重新取证，不得沿用旧策略的「已验证」身份（T1/T2-6）。
    """

    evidence = archive.get('evidence_json') or []
    if isinstance(evidence, str):
        try:
            evidence = json.loads(evidence or '[]')
        except json.JSONDecodeError:
            evidence = []
    snapshot = {}
    for item in evidence:
        if isinstance(item, dict) and item.get('kind') == 'evidence_snapshot':
            snapshot = item
            break
    if not snapshot:
        return [], {'state': 'unknown'}
    retrieval = snapshot.get('retrieval')
    retrieval = dict(retrieval) if isinstance(retrieval, dict) else {}
    retrieval['state'] = analysis_validator.normalize_retrieval_state(retrieval.get('state'))
    pairs = _normalize_evidence_pairs(snapshot.get('items') or [])
    return pairs, retrieval


def _frozen_core_projection(archive):
    """T12（r193 裁定 §2）：复用路径的唯一正式来源是已发布档案冻结的 structured_json。

    返回 {'local_analysis','claims','validation'} 投影；冻结结构缺失/损坏时返回 None，
    由调用方显式标记 core_status='unavailable'，绝不用当前重算结论填空。
    """
    structured = (archive or {}).get('structured_json')
    if isinstance(structured, str):
        try:
            structured = json.loads(structured or '{}')
        except json.JSONDecodeError:
            structured = {}
    if not isinstance(structured, dict):
        return None
    local_analysis = structured.get('local_analysis')
    if not local_analysis:
        return None
    return {
        'local_analysis': local_analysis,
        'claims': structured.get('claims') or [],
        'validation': structured.get('validation') or {},
    }


_WANGSHUAI_WORDS = ('身旺', '身强', '中和', '身弱', '从强', '从弱')
_PATTERN_NAME_RE = re.compile(r'([\u4e00-\u9fa5]{1,3}格)')


def _frozen_core_values(core):
    """冻结投影里用户可见的核心判断：日主旺衰等级与月令格局名（F5 口径）。"""

    local_analysis = (core or {}).get('local_analysis') or {}
    wangshuai = local_analysis.get('wangshuai') or {}
    pattern = local_analysis.get('pattern') or {}
    return {
        'wangshuai_grade': str(wangshuai.get('grade') or ''),
        'pattern_name': str(pattern.get('name') or ''),
    }


def _detect_frozen_core_conflict(text, core):
    """正文与冻结档案的旺衰/格局是否冲突（F5：换问法不得静默翻转核心判断）。

    只认显式断言：正文出现与冻结等级不同的旺衰词、或与冻结格局不同的格局名即冲突。
    返回 observed 与 fields（无冲突时 fields 为空），由调用方决定如何显式呈现。
    """

    frozen = _frozen_core_values(core)
    body = text or ''
    observed_grades = [word for word in _WANGSHUAI_WORDS if word in body]
    observed_patterns = sorted(set(_PATTERN_NAME_RE.findall(body)))
    fields = []
    if frozen['wangshuai_grade'] and observed_grades and frozen['wangshuai_grade'] not in observed_grades:
        fields.append('wangshuai_grade')
    if frozen['pattern_name'] and observed_patterns and frozen['pattern_name'] not in observed_patterns:
        fields.append('pattern_name')
    return {
        'observed': {'wangshuai_grades': observed_grades, 'pattern_names': observed_patterns},
        'fields': fields,
    }


def _validate_archive_anchor(chart_id, archive_id, report_tab):
    """F5（e438 裁定 §4）：把追问锚到一份已发布档案。

    拒绝：档案不存在、不属于该命主、非已发布、非聊天类、所绑命盘版本缺失、
    冻结结构缺失。返回 (archive, chart, core)。
    """

    archive = data_store.get_archive(archive_id)
    if not archive:
        raise HTTPException(404, f"Archive not found: {archive_id}")
    if str(archive.get('chart_id') or '') != str(chart_id):
        raise HTTPException(409, 'Archive does not belong to this chart')
    if str(archive.get('status') or '') != 'published':
        raise HTTPException(409, f"Archive is not published: {archive_id}")
    archive_type = str(archive.get('analysis_type') or '')
    # 聊天类档案服务所有聊天追问；period/event 类只服务同类型同主题
    if archive_type != analysis_conditions.ANALYSIS_TYPE_CHAT and not (
        analysis_conditions.scope_matches(
            archive_type,
            analysis_conditions.ANALYSIS_TYPE_CHAT,
            str(archive.get('topic') or ''),
            report_tab,
        )
    ):
        raise HTTPException(409, f"Archive does not serve this topic: {archive_id}")
    version = int(archive.get('chart_version') or 1)
    chart_row = data_store.get_chart_version(chart_id, version)
    chart = (chart_row or {}).get('chart_data')
    if not chart:
        raise HTTPException(409, f"Chart version {version} unavailable for archive {archive_id}")
    core = _frozen_core_projection(archive)
    if not core:
        raise HTTPException(409, f"Archive has no frozen core projection: {archive_id}")
    core['chart_version'] = version
    return archive, chart, core


async def _anchored_followup_stream(chart_id, message, archive_id, report_tab,
                                    chart, core, reasoning_mode):
    """F5：从已发布档案发起追问——以该档案冻结的旺衰/格局为准，且不发布新档案。"""

    frozen_text = ((data_store.get_archive(archive_id) or {}).get('narrative_text') or '')
    frozen_values = _frozen_core_values(core)
    enriched = dict(chart)
    enriched['_analysis'] = core.get('local_analysis') or {}

    prompt_engine = PromptEngine(reasoning_mode=reasoning_mode)
    question = (
        f'已发布分析档案（命盘版本 {core.get("chart_version")}，档案 {archive_id}）的结论如下：\n'
        f'{frozen_text[:1500]}\n\n'
        f'请只在这个档案的旺衰（{frozen_values["wangshuai_grade"]}）与格局'
        f'（{frozen_values["pattern_name"]}）判断之内回答追问，不要改写核心结论。\n'
        f'追问：{message}'
    )
    system_prompt, enriched_msg = prompt_engine.assemble(
        chart=enriched,
        pre_analysis=core.get('local_analysis') or {},
        topic=report_tab,
        question=question,
    )

    yield _sse_event('tool', {'name': '档案追问'})
    yield _sse_event('reply', {'text': '正在基于已发布档案回答追问…\n\n'})

    stream_holder = {'error': None, 'completed': False}
    # R-63：追问同样可能因为模型不可用而没有回答，done 必须说清
    followup_degrade = ''
    answer_text = ''
    for event in _guard_model_stream(
        _stream_claude(enriched, enriched_msg, system_prompt=system_prompt), stream_holder
    ):
        if event.get('type') == 'error':
            stream_holder['error'] = stream_holder['error'] or (event.get('text') or 'upstream_error')
            yield _sse_event('reply', {'text': '\n\n⚠️ ' + (event.get('text') or '')})
            followup_degrade = '模型调用失败'
            break
        if event.get('type') == 'text_delta':
            delta = event.get('text') or ''
            if not delta:
                continue
            answer_text += delta
            yield _sse_event('reply', {'text': delta})

    conflict = _detect_frozen_core_conflict(answer_text, core)
    core_status = 'frozen'
    if conflict['fields']:
        core_status = 'frozen_conflict'
        yield _sse_event('error', {
            'error': 'frozen_core_conflict',
            'detail': {
                'archive_id': archive_id,
                'fields': conflict['fields'],
                'frozen': frozen_values,
                'observed': conflict['observed'],
            },
        })
        label = {'wangshuai_grade': '旺衰', 'pattern_name': '格局'}
        yield _sse_event('reply', {
            'text': (
                '\n\n⚠️ 回答中的'
                + '、'.join(label.get(field, field) for field in conflict['fields'])
                + f'与本档案冻结判断不一致，已以档案为准：日主{frozen_values["wangshuai_grade"] or "—"}，'
                + f'{frozen_values["pattern_name"] or "—"}。'
            ),
        })

    # 追问不发布新档案：冻结档案不被改写，也不产生新的正式结论。
    current = data_store.get_archive(archive_id) or {}
    yield _sse_event('done', {
        'corrections': 0,
        'analysis_id': None,
        'archive_id': archive_id,
        'condition_key': current.get('condition_key'),
        'reused': True,
        'chart_version': int((data_store.get_chart(chart_id) or {}).get('version') or 1),
        'core_status': core_status,
        'core': frozen_values,
        'degraded': followup_degrade,
        'conflict_note': _archive_conflict_note(current),
    })




def _publish_archive(chart_id, condition_key, factors, topic, conclusions, text,
                     chart=None, evidence=None, retrieval=None, chart_version=1):
    """candidate → validated → published；校验层不通过则置 failed 并抛出。"""
    structured = {
        'local_analysis': conclusions or {},
        'judgments': (conclusions or {}).get('judgments') or [],
        'wangshuai': (conclusions or {}).get('wangshuai'),
        'pattern': (conclusions or {}).get('pattern'),
    }
    evidence_payload = _archive_evidence(conclusions)
    if retrieval is not None:
        evidence_payload.append({'kind': 'knowledge_retrieval', **retrieval})
    if (conclusions or {}).get('rule_version'):
        # R-P05-1/R-P05-2：主题规则清单与冲突对随档案冻结登记，页面/PDF 只读发布时口径
        evidence_payload.append({'kind': 'rule_set', 'version': conclusions.get('rule_version'),
                                 'topic': topic or '',
                                 'theme_rule_ids': rule_registry.theme_rule_ids(topic),
                                 'conflicts': rule_registry.conflicting_rules()})
    # T1/T2（r193 裁定 §2）：正式生成与修订发布共用同一冻结证据快照、检索状态与验证策略。
    evidence_pairs = _normalize_evidence_pairs(evidence)
    retrieval_state = analysis_validator.normalize_retrieval_state((retrieval or {}).get('state'))
    if evidence is not None:
        evidence_payload.append({
            'kind': 'evidence_snapshot',
            'retrieval': dict(retrieval or {}, state=retrieval_state),
            'items': evidence_pairs,
        })
    evidence_payload.append({
        'kind': 'validation_strategy',
        'version': analysis_validator.VALIDATION_STRATEGY_VERSION,
        'retrieval_state': retrieval_state,
    })
    # P07 校验层 + 结构化 claim 支撑门：候选只能解释已校验的基础判断，
    # 捏造/曲解/注入/截断/无依据确定断言/错误来源绑定一律拒绝。
    check = analysis_validator.validate_candidate(
        text, chart=chart, conclusions=conclusions, evidence=evidence_pairs,
        retrieval_state=retrieval_state,
    )
    structured['claims'] = [dict(claim) for claim in check.claims]
    structured['validation'] = {
        'strategy': analysis_validator.VALIDATION_STRATEGY_VERSION,
        'retrieval_state': retrieval_state,
        'checks': dict(check.checks),
    }
    archive = data_store.save_archive_candidate(
        chart_id=chart_id,
        condition_key=condition_key,
        condition_factors=factors,
        analysis_type=analysis_conditions.ANALYSIS_TYPE_CHAT,
        topic=topic,
        structured_json=structured,
        evidence_json=evidence_payload,
        narrative_text=text,
        chart_version=int(chart_version or 1),
    )
    if not check.ok:
        codes = ','.join(sorted({i.code for i in check.blocking}))
        data_store.transition_archive(
            archive['id'], 'failed', reason=f'validator:{codes}'[:200], actor='validator',
        )
        raise analysis_validator.ValidationRejected(check)
    try:
        data_store.transition_archive(
            archive['id'], 'validated',
            reason='rules-v1: structured conclusions + evidence', actor='validator',
            validated_by='rules-v1',
        )
        data_store.transition_archive(
            archive['id'], 'published', reason='first publish after validation', actor='publisher',
        )
    except data_store.ArchiveConflictError as exc:
        # 并发发布竞态：另一进程已发布同一条件，本候选被胜利版本取代，不留无主 validated 行
        winner = data_store.get_archive_by_condition(condition_key, status='published')
        if winner and winner['id'] != archive['id']:
            data_store.transition_archive(
                archive['id'], 'superseded',
                reason=f'superseded_by:{winner["id"]}', actor='publisher',
            )
        raise
    except archive_contract.ArchiveTransitionError as exc:
        data_store.transition_archive(archive['id'], 'failed', reason=str(exc), actor='validator')
        raise
    return data_store.get_archive(archive['id'])


class ConsultationFactRequest(BaseModel):
    fact_type: str = Field(..., min_length=1, max_length=40)
    fact_key: str = Field(..., min_length=1, max_length=200)
    fact_value: str = Field(..., min_length=1, max_length=2000)
    source: str = Field('user_stated', pattern='^(user_stated|imported|professional)$')
    note: str | None = Field(None, max_length=1000)


class FactRetractRequest(BaseModel):
    reason: str = Field('', max_length=1000)


class ArchiveRevisionRequest(BaseModel):
    fact_ids: list[str] = Field(default_factory=list, max_length=50)
    reason: str = Field(..., max_length=1000)

    @field_validator('reason')
    @classmethod
    def _require_reason(cls, value):
        text = (value or '').strip()
        if not text:
            raise ValueError('修订必须写明原因')
        return text


@app.post("/api/charts/{chart_id}/facts")
def api_create_consultation_fact(chart_id: str, req: ConsultationFactRequest):
    """登记咨询事实（不改出生资料；已发布档案内容不变）。"""
    if not data_store.get_chart(chart_id):
        raise HTTPException(404, f"Chart not found: {chart_id}")
    fact = data_store.save_consultation_fact(
        chart_id, req.fact_type, req.fact_key, req.fact_value,
        source=req.source, note=req.note,
    )
    return {'fact': fact}


@app.get("/api/charts/{chart_id}/facts")
def api_list_consultation_facts(
    chart_id: str,
    status: str = Query('active'),
    limit: int = Query(200, ge=1, le=1000),
):
    if not data_store.get_chart(chart_id):
        raise HTTPException(404, f"Chart not found: {chart_id}")
    return {'facts': data_store.list_consultation_facts(chart_id, status=status or None, limit=limit)}


@app.post("/api/charts/{chart_id}/facts/{fact_id}/retract")
def api_retract_consultation_fact(chart_id: str, fact_id: str, req: FactRetractRequest):
    fact = data_store.get_consultation_fact(fact_id)
    if not fact or fact.get('chart_id') != chart_id:
        raise HTTPException(404, f"Fact not found: {fact_id}")
    updated = data_store.retract_consultation_fact(fact_id, reason=req.reason)
    return {'fact': updated}


@app.post("/api/archives/{archive_id}/revisions")
def api_propose_archive_revision(archive_id: str, req: ArchiveRevisionRequest):
    """提出修订提案：记录原因、事实与影响范围，不改动已发布档案内容。"""
    archive = data_store.get_archive(archive_id)
    if not archive:
        raise HTTPException(404, f"Archive not found: {archive_id}")
    if archive.get('status') != 'published':
        raise HTTPException(409, f"Archive is not published: {archive.get('status')}")

    facts = []
    for fact_id in req.fact_ids:
        fact = data_store.get_consultation_fact(fact_id)
        if not fact:
            raise HTTPException(404, f"Fact not found: {fact_id}")
        if fact.get('chart_id') != archive.get('chart_id'):
            raise HTTPException(409, f"Fact {fact_id} belongs to another chart")
        facts.append(fact)

    topic = archive.get('topic') or 'general'
    impact_scope = (
        f'period_analysis_only:topic={topic};'
        f'base_chart_unchanged:True;birth_info_immutable:True'
    )
    diff = {
        'base_archive_id': archive_id,
        'base_condition_key': archive.get('condition_key'),
        'added_facts': facts,
        'impact_scope': impact_scope,
        'status_effect': 'proposal_only:published_archive_content_unchanged',
    }
    revision = data_store.save_archive_revision(
        archive_id=archive_id,
        chart_id=archive.get('chart_id'),
        reason=req.reason,
        fact_ids=[f['id'] for f in facts],
        diff=diff,
        impact_scope=impact_scope,
    )
    return {'revision': revision}


@app.get("/api/archives/{archive_id}/revisions")
def api_list_archive_revisions(archive_id: str, limit: int = Query(50, ge=1, le=200)):
    if not data_store.get_archive(archive_id):
        raise HTTPException(404, f"Archive not found: {archive_id}")
    return {'revisions': data_store.list_archive_revisions(archive_id, limit=limit)}


class RevisionPublishRequest(BaseModel):
    narrative_text: str = Field(..., min_length=1, max_length=20000)
    conclusions: dict | None = None
    decided_by: str = Field('user', max_length=80)


def _validate_revision_target(archive_id: str, revision_id: str):
    """修订发布的共同前置校验：published 档案 + 属于该档案的 proposed 修订。"""
    base = data_store.get_archive(archive_id)
    if not base:
        raise HTTPException(404, f"Archive not found: {archive_id}")
    if base.get('status') != 'published':
        raise HTTPException(409, f"Base archive is not published: {base.get('status')}")
    revision = data_store.get_archive_revision(revision_id)
    if not revision or revision.get('archive_id') != archive_id:
        raise HTTPException(404, f"Revision not found: {revision_id}")
    if revision.get('status') != 'proposed':
        raise HTTPException(409, f"Revision already decided: {revision.get('status')}")
    return base, revision


def _revision_condition(base):
    """修订候选身份：基础身份 + 当前全部有效事实集合（H_facts）。"""
    facts = data_store.list_consultation_facts(base['chart_id'], status='active', limit=500)
    fact_payload = [
        {'type': f.get('fact_type'), 'key': f.get('fact_key'), 'value': f.get('fact_value')}
        for f in facts
    ]
    fact_hash = (
        analysis_conditions.sha256_hex(analysis_conditions.canonical_json(fact_payload))
        if fact_payload else ''
    )
    factors = json.loads(json.dumps(base.get('condition_factors') or {}))
    factors['H_facts'] = {'fact_set_hash': fact_hash or 'none'}
    # 修订发布走当前验证策略：策略升级必须改变身份，旧策略档案不得被当已验证结果沿用
    factors = analysis_conditions.apply_validation_strategy(factors)
    # T1/T2-6：修订候选的证据口径 = 基础档案冻结快照（旧档案无快照 → unknown/none），
    # 不得让身份声称一个本次门并未校验过的检索状态。
    _pairs, retrieval = _frozen_evidence_from_archive(base)
    knowledge = factors.setdefault('D_knowledge', {})
    knowledge['retrieval_state'] = retrieval.get('state') or 'unknown'
    knowledge['evidence_sha256'] = retrieval.get('evidence_hash') or 'none'
    return factors, analysis_conditions.compute_condition_key(factors)


def _publish_revision_archive(archive_id, revision_id, narrative_text,
                              conclusions=None, decided_by='user'):
    """S6/R-P06-7 共用：修订提案 → 新候选（事实集合入身份）→ 校验 → 发布新版 → 旧版 superseded。

    published 内容不可变：旧版只做生命周期迁移，正文/结构化结论原样保留。
    """
    base, _revision = _validate_revision_target(archive_id, revision_id)

    chart_row = data_store.get_chart_version(
        base['chart_id'], int(base.get('chart_version') or 1))
    chart = (chart_row or {}).get('chart_data') or _get_chart(base['chart_id'])
    if not chart:
        raise HTTPException(409, "Chart data unavailable for revision")

    factors, condition_key = _revision_condition(base)
    existing = data_store.get_archive_by_condition(condition_key, status='published')
    if existing:
        raise HTTPException(409, f"Revision condition already published: {existing.get('id')}")

    structured = base.get('structured_json') or {}
    conclusions = conclusions or structured.get('local_analysis') or {}
    # T1/T2-1：修订发布继承基础档案冻结的证据快照与检索状态，与正式生成共用同一支撑门
    evidence_pairs, retrieval = _frozen_evidence_from_archive(base)
    try:
        new_archive = _publish_archive(
            base['chart_id'], condition_key, factors, base.get('topic') or '',
            conclusions, narrative_text,
            chart=chart,
            evidence=evidence_pairs,
            retrieval=retrieval,
            chart_version=int(base.get('chart_version') or 1),
        )
    except analysis_validator.ValidationRejected as e:
        raise HTTPException(422, e.to_dict())
    except data_store.ArchiveConflictError as e:
        raise HTTPException(409, f"Revision publish conflict: {e}")

    try:
        data_store.transition_archive(
            archive_id, 'superseded',
            reason=f"superseded_by:{new_archive['id']}", actor='publisher')
    except Exception as e:  # noqa: BLE001 - 新版已发布，旧版迁移失败只记录
        logger.warning("Failed to supersede base archive %s: %s", archive_id, e)

    revision = data_store.mark_revision_published(revision_id, new_archive['id'], decided_by)
    return {'archive': new_archive, 'revision': revision, 'superseded_archive_id': archive_id}


@app.post("/api/archives/{archive_id}/revisions/{revision_id}/publish")
def api_publish_archive_revision(archive_id: str, revision_id: str, req: RevisionPublishRequest):
    """S6：修订提案 → 校验 → 发布新版 → 旧版 superseded（走共用助手）。"""
    return _publish_revision_archive(
        archive_id, revision_id, req.narrative_text,
        conclusions=req.conclusions, decided_by=req.decided_by)


@app.get("/api/archives/{archive_id}/revisions/{revision_id}/regenerate/stream")
async def api_revision_regenerate_stream(archive_id: str, revision_id: str):
    """R-P06-7：修订重生成走既有模型流式链路（SSE），计入请求账本。

    前置校验失败 → HTTP 404/409；流中上游失败或发布校验拒绝 → SSE error 事件，
    修订保持 proposed；账本按实际结果落 succeeded/failed/unknown。
    """
    base, revision = _validate_revision_target(archive_id, revision_id)
    chart_row = data_store.get_chart_version(
        base['chart_id'], int(base.get('chart_version') or 1))
    chart = (chart_row or {}).get('chart_data') or _get_chart(base['chart_id'])
    if not chart:
        raise HTTPException(409, "Chart data unavailable for revision")

    factors, condition_key = _revision_condition(base)
    existing = data_store.get_archive_by_condition(condition_key, status='published')
    if existing:
        raise HTTPException(409, f"Revision condition already published: {existing.get('id')}")

    topic = base.get('topic') or 'sihechu'
    conclusions = (base.get('structured_json') or {}).get('local_analysis') or {}
    enriched = dict(chart)
    if conclusions:
        enriched['_analysis'] = conclusions
    question = (
        '请根据修订指示重新生成本主题分析：' + (revision.get('reason') or '')
        + '。请基于当前全部有效事实重新给出完整分析与结论。'
    )

    inflight_is_owner = False
    if condition_key:
        inflight_is_owner, _inflight_event = _archive_inflight_begin(condition_key)

    async def _impl():
        final_text = ''
        archive_id_out = None

        yield _sse_event('tool', {'name': '修订重生成分析'})
        yield _sse_event('reply', {'text': '正在调用玄机子 AI 分析…\n\n'})
        await asyncio.sleep(0.05)

        prompt_engine = PromptEngine(reasoning_mode='normal')
        system_prompt, enriched_msg = prompt_engine.assemble(
            chart=enriched, pre_analysis=conclusions, topic=topic, question=question,
        )

        request_id = None
        try:
            _ledger_cfg = claude_api.get_ai_config() or {}
            request_id = data_store.start_model_request(
                base['chart_id'], condition_key,
                _ledger_cfg.get('provider'), _ledger_cfg.get('model'),
            )
        except Exception as e:  # noqa: BLE001
            logger.warning("Failed to record revision model request for chart %s: %s",
                           base['chart_id'], e)
        stream_holder = {'error': None, 'completed': False}
        # R-63：修订流同样要能说清「这次模型没答成」
        revision_degrade = ''

        for event in _guard_model_stream(
            _stream_claude(enriched, enriched_msg, system_prompt=system_prompt), stream_holder
        ):
            if event.get('type') == 'error':
                stream_holder['error'] = stream_holder['error'] or (event.get('text') or 'upstream_error')
                revision_degrade = '模型调用失败'
                yield _sse_event('reply', {'text': '\n\n⚠️ ' + (event.get('text') or '')})
                break
            if event.get('type') == 'text_delta':
                delta = event.get('text') or ''
                if not delta:
                    continue
                final_text += delta
                yield _sse_event('reply', {'text': delta})

        if request_id:
            _request_status = ('succeeded' if stream_holder['completed']
                               else 'failed' if stream_holder['error'] else 'unknown')
            try:
                data_store.finish_model_request(request_id, _request_status, stream_holder['error'])
            except Exception as e:  # noqa: BLE001
                logger.warning("Failed to finish revision model request %s: %s", request_id, e)

        # 契约（P06/S5 同款）：只有本次外部调用正常结束才发布；失败必须留痕，半成品不得发布
        if final_text.strip() and stream_holder['completed']:
            try:
                result = _publish_revision_archive(archive_id, revision_id, final_text)
                archive_id_out = result['archive']['id']
                try:
                    data_store.save_report(base['chart_id'], topic, final_text,
                                           archive_id=archive_id_out)
                except Exception as e:  # noqa: BLE001
                    logger.warning("Failed to bind report tab %s to revision archive: %s", topic, e)
            except analysis_validator.ValidationRejected as e:
                yield _sse_event('error', {'error': 'validation_rejected', 'detail': e.to_dict()})
            except data_store.ArchiveConflictError as e:
                yield _sse_event('error', {'error': 'archive_conflict', 'detail': str(e)})
            except archive_contract.ArchiveTransitionError as e:
                yield _sse_event('error', {'error': 'transition_failed', 'detail': str(e)})
            except HTTPException as e:
                yield _sse_event('error', {'error': 'conflict', 'detail': str(e.detail)})

        yield _sse_event('done', {
            'corrections': 0,
            'degraded': revision_degrade,
            'archive_id': archive_id_out,
            'revision_id': revision_id,
            'condition_key': condition_key,
            'reused': False,
            'chart_version': int((data_store.get_chart(base['chart_id']) or {}).get('version') or 1),
        })

    async def event_stream():
        # S4 契约同款：无论正常结束、上游报错还是客户端中断，单飞登记都必须释放
        try:
            async for _ev in _impl():
                yield _ev
        finally:
            if inflight_is_owner and condition_key:
                _archive_inflight_end(condition_key)

    return StreamingResponse(event_stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/api/archives")
async def api_list_archives(chart_id: str, status: str = Query('published'), limit: int = Query(50)):
    """列出命主的分析档案（默认已发布）。"""
    return {
        'chart_id': chart_id,
        'archives': data_store.list_chart_archives(chart_id, status=status or None, limit=limit),
    }


@app.get("/api/archives/{archive_id}")
async def api_get_archive(archive_id: str):
    """按档案 id 读取已发布/历史版本（P08：页面与 PDF 同源、旧版可回读）。"""
    archive = data_store.get_archive(archive_id)
    if not archive:
        raise HTTPException(404, f"Archive not found: {archive_id}")
    return archive


@app.get("/api/requests")
async def api_list_model_requests(
    chart_id: str | None = None,
    status: str | None = None,
    limit: int = Query(100, ge=1, le=500),
):
    """列出外部模型请求账本（崩溃/响应未知也要可查）。"""
    if status and status not in data_store.REQUEST_STATUSES:
        raise HTTPException(422, detail=f'unknown request status: {status}')
    return {'requests': data_store.list_model_requests(chart_id, status, limit)}


_FORMAL_REPORT_START = re.compile(r"(?:#\s*八字排盘|##\s*一[、.．]\s*八字排盘|一、八字排盘)")
# 开头文本先扣住：模型常先寒暄再进报告，直接流出去就再也收不回（R-41）
_PRELUDE_HOLD_CHARS = 40
_PRELUDE_HOLD_HARD = 400


def _rag_enabled() -> bool:
    """BAZI_RAG 开关；1/true/yes/on 视为开启。"""
    return str(os.environ.get('BAZI_RAG') or '').strip().lower() in ('1', 'true', 'yes', 'on')


def _similar_cases_section(chart: dict) -> str:
    """把「类似命例」检索结果拼成 system_prompt 小节（R-41）。"""
    try:
        cases = PromptEngine().retrieve_similar_cases(chart)
    except Exception as e:  # noqa: BLE001
        logger.warning("Similar-case retrieval failed: %s", e)
        cases = []
    lines = [
        '## 类似命例（仅供参考，非当前命主）',
        '以下命例来自其他命主，只用于格局对照，不得直接照搬结论。',
    ]
    lines.extend(cases or ['（本次未检索到相似命例，请仅依据本盘分析。）'])
    return "\n".join(lines)


_VALID_CHAT_TOPICS = frozenset({
    'sihechu', 'wealth', 'marriage', 'career', 'health',
    'name', 'liunian', 'hehun', 'deep_report', 'overview',
})
_CHAT_DATA_SEPARATORS = ('候选名字：', '评测数据：', '合婚数据：', '流年数据：', '\n{', '\n[')


def _detect_chat_tab(msg: str, explicit_topic: str | None = None) -> str:
    """根据显式参数或提示词指令前缀识别归档/检索主题，不扫注入的 JSON 数据段。"""
    if explicit_topic and explicit_topic in _VALID_CHAT_TOPICS:
        return explicit_topic
    raw = str(msg or '')
    cut = len(raw)
    for sep in _CHAT_DATA_SEPARATORS:
        idx = raw.find(sep)
        if idx != -1 and idx < cut:
            cut = idx
    head = raw[:cut]
    if '合婚分析模板' in head or '合婚' in head:
        return 'hehun'
    if '名字分析模板' in head or any(kw in head for kw in ('取名', '名字', '改名')):
        return 'name'
    if '流年分析模板' in head:
        return 'liunian'
    if '深度报告' in head or '15章' in head:
        return 'deep_report'
    if any(kw in head for kw in ('财运', '发财', '投资', '赚钱', '破财')):
        return 'wealth'
    if any(kw in head for kw in ('感情', '婚姻', '结婚', '恋爱', '桃花', '夫妻')):
        return 'marriage'
    if any(kw in head for kw in ('事业', '工作', '官运', '升职', '跳槽', '创业')):
        return 'career'
    if any(kw in head for kw in ('健康', '疾病', '身体')):
        return 'health'
    if any(kw in head for kw in ('流年', '今年', '明年', '2025', '2026', '2027', '2028', '生肖运')):
        return 'liunian'
    return 'sihechu'


@app.get("/api/chat/stream")
async def chat_stream(
    chart_id: str,
    message: str,
    reasoning_mode: str = Query('normal'),
    memory_mode: str = Query('none'),
    archive_id: str | None = Query(None),
    topic: str | None = Query(None),
    classic_supply: bool | None = Query(None),  # v1.1 项 5：请求级供给开关，None 跟随环境
    request: Request = None,  # FastAPI 注入；测试显式传桩
):
    """SSE streaming chat — pre-analyzes chart, searches KB, then calls AI."""
    chart = _get_chart(chart_id)
    if not chart:
        async def err_stream():
            yield _sse_event('reply', {'text': '请先提供出生信息进行排盘。'})
            yield _sse_event('done', {'corrections': 0})
        return StreamingResponse(err_stream(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    report_tab = "overview"

    # ---- Pre-analysis: compute structured judgments, search KB ----
    try:
        conclusions = _auto_analyze(chart)
    except Exception:
        conclusions = {}

    # Search knowledge base for relevant gejue
    kb_gejue = []
    topic_kw_map = {
        'wealth': '财运 财星 投资',
        'marriage': '婚姻 夫妻 感情 配偶',
        'career': '事业 官运 官职 升迁',
        'health': '健康 疾病 寿元 身体',
        'name': '取名 姓名',
        'hehun': '合婚 婚姻 配偶 夫妻',
        'sihechu': '格局 用神 旺衰 命运',
        'deep_report': '格局 用神 旺衰 命运',
        'overview': '命盘 格局 用神 运势',
        'liunian': '流年 太岁 运势 吉凶',
    }
    report_tab = _detect_chat_tab(message, explicit_topic=topic)

    if archive_id:
        # F5（e438 裁定 §4）：从已发布档案发起追问，核心结论以冻结档案为准
        anchor_archive, anchor_chart, anchor_core = _validate_archive_anchor(
            chart_id, archive_id, report_tab)
        return StreamingResponse(
            _anchored_followup_stream(
                chart_id, message, archive_id, report_tab,
                anchor_chart, anchor_core, reasoning_mode,
            ),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )
    if reasoning_mode not in ('normal', 'trusted'):
        reasoning_mode = 'normal'
    if memory_mode == 'full':
        raise HTTPException(400, 'memory_mode=full is not supported yet')
    if memory_mode not in ('none', 'summary'):
        memory_mode = 'none'
    conversation_summary = None
    conversation_summary_id = None
    if memory_mode == 'summary':
        summary = data_store.get_latest_conversation_summary(chart_id, summary_type='trusted_advisor')
        if summary:
            conversation_summary = _sanitize_memory_text(summary.get('summary_text'), limit=1200)
            conversation_summary_id = summary.get('id')
    kb_query = _kb_query_for(report_tab, message, topic_kw_map)
    kb_gejue = []
    kb_results = []
    # P05：检索失败 / 空结果 / 成功必须可区分；失败不能默认为“无反证”
    kb_state = {'state': 'failed', 'query': kb_query, 'count': 0,
                'evidence_hash': None, 'error': None}
    try:
        kb = _get_kb()
        try:
            kb_results = kb.fulltext_search(kb_query, 5)
        finally:
            kb.close()
        kb_gejue = [r.get('text', '')[:200] for r in kb_results if r.get('text')]
        kb_state['count'] = len(kb_gejue)
        kb_state['state'] = 'ok' if kb_gejue else 'empty'
    except Exception as exc:  # noqa: BLE001 - 检索失败必须留痕
        kb_state['error'] = f'{type(exc).__name__}: {exc}'[:300]
        logger.warning("Knowledge search failed for chart %s: %s", chart_id, kb_state['error'])
    kb_state['evidence_hash'] = _evidence_hash(kb_gejue)

    # 四书供给：开关关 → 令牌为空、片段即旧口径；故障 → 三不（不读档、不合并、不写档）
    classic_supply = _classic_supply_decision(kb_query, kb_gejue, override=classic_supply)
    archive_factors, archive_key = _build_archive_identity(
        chart_id, chart, message, report_tab, reasoning_mode, memory_mode,
        conversation_summary, kb_gejue, kb_state,
        classic_token=classic_supply['token'],
    )
    # 故障态的键照常计算（诊断与请求记账用），但不得充当读档/合并/写档的凭据
    archive_gate = None if classic_supply['blocks_archive'] else archive_key

    reused_archive = None
    if archive_gate:
        try:
            candidate_archive = data_store.get_archive_by_condition(archive_key, status='published')
        except Exception as e:
            logger.warning("Archive lookup failed for chart %s: %s", chart_id, e)
            candidate_archive = None
        if candidate_archive and analysis_conditions.scope_matches(
            candidate_archive.get('analysis_type'),
            analysis_conditions.ANALYSIS_TYPE_CHAT,
            candidate_archive.get('topic'),
            report_tab,
        ) and _archive_validation_strategy(candidate_archive) == (
            analysis_validator.VALIDATION_STRATEGY_VERSION
        ):
            reused_archive = candidate_archive

    # S4：同条件并发只放一个请求真正生成，其余等待其发布后复用同一版本
    inflight_is_owner = False
    if archive_gate and not reused_archive:
        for _attempt in range(3):
            inflight_is_owner, inflight_event = _archive_inflight_begin(archive_key)
            if inflight_is_owner:
                break
            await asyncio.to_thread(inflight_event.wait, ARCHIVE_INFLIGHT_WAIT_SECONDS)
            try:
                raced_archive = data_store.get_archive_by_condition(archive_key, status='published')
            except Exception as e:
                logger.warning("Archive lookup after wait failed for chart %s: %s", chart_id, e)
                raced_archive = None
            if raced_archive and analysis_conditions.scope_matches(
                raced_archive.get('analysis_type'),
                analysis_conditions.ANALYSIS_TYPE_CHAT,
                raced_archive.get('topic'),
                report_tab,
            ) and _archive_validation_strategy(raced_archive) == (
                analysis_validator.VALIDATION_STRATEGY_VERSION
            ):
                reused_archive = raced_archive
                inflight_is_owner = False
                break

    if reused_archive:
        archived_text = reused_archive.get('narrative_text') or ''
        # T12：核心结论只从冻结档案投影，不用当前重算结论填空
        core_projection = _frozen_core_projection(reused_archive)
        core_status = 'frozen' if core_projection else 'unavailable'
        # 复用结论不等于复用审计：聊天轮次仍登记，但明确标记来源为已发布档案
        reuse_analysis_id = None
        analysis_persist_error = None
        output_audit_persisted = False
        output_audit_error = None
        _client_id = None
        try:
            _client_id = data_store.get_client_for_chart(chart_id)
            reuse_analysis = data_store.save_analysis(
                client_id=_client_id,
                chart_id=chart_id,
                analysis_type='chat',
                topic=report_tab,
                question=message,
                ai_text=archived_text,
                structured_summary={
                    'archive_reuse': True,
                    'archive_id': reused_archive.get('id'),
                    'condition_key': archive_key,
                    'core': core_projection,
                    'core_status': core_status,
                },
                report_tab=report_tab,
            )
            reuse_analysis_id = reuse_analysis.get('id')
        except Exception as e:  # noqa: BLE001 - 分析持久化失败必须显式上报
            analysis_persist_error = f'{type(e).__name__}: {e}'[:300]
            logger.warning("Failed to persist archive reuse analysis for chart %s: %s", chart_id, e)
        if reuse_analysis_id:
            try:
                ai_cfg = claude_api.get_ai_config() or {}
            except Exception:
                ai_cfg = {}
            try:
                _engine = PromptEngine(reasoning_mode=reasoning_mode)
                _prompt_version = _engine.prompt_version
                _reasoning_protocol = _engine.reasoning_protocol
            except Exception:
                _prompt_version, _reasoning_protocol = 'unknown', 'unknown'
            try:
                data_store.save_model_output(
                    analysis_id=reuse_analysis_id,
                    chart_id=chart_id,
                    client_id=_client_id,
                    provider=ai_cfg.get('provider'),
                    model=ai_cfg.get('model'),
                    method='archive_reuse',
                    prompt_version=_prompt_version,
                    reasoning_protocol=_reasoning_protocol,
                    domain=report_tab,
                    question=message,
                    input_hash=archive_key,
                    raw_prompt=None,
                    raw_output=archived_text,
                    parsed_answer=None,
                    structured_reasoning_json={
                        'local_analysis': (core_projection or {}).get('local_analysis'),
                        'claims': (core_projection or {}).get('claims') or [],
                        'validation': (core_projection or {}).get('validation') or {},
                        'core_status': core_status,
                        'confidence': None,
                        'reused': True,
                        'archive_id': reused_archive.get('id'),
                        'reasoning_mode': reasoning_mode,
                        'memory_mode': memory_mode,
                        'conversation_summary_id': conversation_summary_id,
                    },
                )
                output_audit_persisted = True
            except Exception as e:  # noqa: BLE001 - 输出审计失败单独上报，保留已写入的真实 analysis_id
                output_audit_error = f'{type(e).__name__}: {e}'[:300]
                logger.warning("Failed to log archive reuse for chart %s: %s", chart_id, e)
        if reasoning_mode == 'trusted':
            # 复用结论不等于复用记忆：trusted 模式仍要为本次对话登记摘要
            try:
                import uuid
                summary_text = _build_conversation_summary_text(
                    chart, message, archived_text, previous_summary=conversation_summary
                )
                data_store.save_conversation_summary(
                    id=f"sum_{uuid.uuid4().hex[:12]}",
                    chart_id=chart_id,
                    client_id=data_store.get_client_for_chart(chart_id),
                    summary_type='trusted_advisor',
                    summary_text=summary_text,
                    key_facts_json=json.dumps([str(message)[:120]], ensure_ascii=False),
                    preference_json=json.dumps(
                        {'reasoning_mode': 'trusted', 'memory_mode': memory_mode},
                        ensure_ascii=False,
                    ),
                    source_output_ids_json='[]',
                )
            except Exception as e:
                logger.warning("Failed to save conversation summary on archive reuse for chart %s: %s", chart_id, e)

        # 页面报告页与聊天复用同一份已发布档案文本（P06 三入口同源）
        if report_tab:
            try:
                data_store.save_report(chart_id, report_tab, archived_text,
                                       archive_id=reused_archive.get('id'))
            except Exception as e:
                logger.warning("Failed to bind report tab %s to reused archive: %s", report_tab, e)

        async def archive_stream():
            yield _sse_event('tool', {'name': '已发布档案'})
            yield _sse_event('reply', {'text': archived_text})
            yield _sse_event('report', {'text': archived_text, 'tab': report_tab})
            yield _sse_event('done', {
                'corrections': 0,
                'archive_id': reused_archive.get('id'),
                'condition_key': archive_key,
                'reused': True,
                'chart_version': reused_archive.get('chart_version'),
                'degraded': _archive_degraded(reused_archive),
                'conflict_note': _archive_conflict_note(reused_archive),
                'analysis_id': reuse_analysis_id,
                'analysis_persisted': bool(reuse_analysis_id),
                'analysis_persist_error': analysis_persist_error,
                'output_audit_persisted': output_audit_persisted,
                'output_audit_error': output_audit_error,
                'core': core_projection,
                'core_status': core_status,
            })
        return StreamingResponse(archive_stream(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    # Build enriched chart with pre-analysis injected
    enriched = dict(chart)
    if conclusions:
        enriched['_analysis'] = conclusions

    async def _event_stream_impl():
        reply_text = ""
        report_text = ""
        archive_id = None
        _validation_reasons = []

        tool_name_map = {
            'wealth': '财运分析',
            'marriage': '感情分析',
            'career': '事业分析',
            'health': '健康分析',
            'name': '取名分析',
            'hehun': '合婚分析',
            'sihechu': '四合出分析',
            'deep_report': '深度报告',
            'liunian': '流年详批',
        }
        tool_name = tool_name_map.get(report_tab, '四合出分析')

        yield _sse_event('tool', {'name': tool_name})
        yield _sse_event('reply', {'text': '正在调用玄机子 AI 分析…\n\n'})
        await asyncio.sleep(0.05)

        prompt_engine = PromptEngine(reasoning_mode=reasoning_mode, conversation_summary=conversation_summary)
        system_prompt, enriched_msg = prompt_engine.assemble(
            chart=enriched,
            pre_analysis=conclusions,
            topic=report_tab,
            question=message,
        )
        if classic_supply['fragment']:
            enriched_msg += classic_supply['fragment']
        if _rag_enabled():
            system_prompt = f"{system_prompt}\n\n{_similar_cases_section(chart)}"

        in_report = False
        pending = ''

        # 请求账本：先记一笔 pending，再发起外部调用
        request_id = None
        if archive_key:
            try:
                _ledger_cfg = claude_api.get_ai_config() or {}
                request_id = data_store.start_model_request(
                    chart_id,
                    archive_key,
                    _ledger_cfg.get('provider'),
                    _ledger_cfg.get('model'),
                )
            except Exception as e:  # noqa: BLE001
                logger.warning("Failed to record model request for chart %s: %s", chart_id, e)
        stream_holder = {'error': None, 'completed': False}
        # R-63：模型调用失败必须进入 done.degraded，不能只在正文里提示
        model_degrade = {'reason': ''}

        upstream_events = _stream_claude(enriched, enriched_msg, system_prompt=system_prompt)
        model_events = _guard_model_stream(upstream_events, stream_holder)
        client_gone = False
        _disconnect_checks = 0
        client_gone = False
        _cancelled_exc = None
        _disconnect_checks = 0
        try:
            for event in model_events:
                # v1.1 项 1：流式期间周期性探测客户端连接，断连即停止拉取上游 token
                if request is not None and _disconnect_checks % 8 == 0:
                    try:
                        if await request.is_disconnected():
                            client_gone = True
                            logger.info("chat_stream: client disconnected for chart %s, aborting model stream", chart_id)
                            break
                    except Exception:  # noqa: BLE001
                        pass
                _disconnect_checks += 1
                if event.get('type') == 'error':
                    stream_holder['error'] = stream_holder['error'] or (event.get('text') or 'upstream_error')
                    model_degrade['reason'] = '模型调用失败'
                    yield _sse_event('reply', {'text': '\n\n⚠️ ' + (event.get('text') or '')})
                    fallback = _generate_fallback(chart)
                    reply_text += fallback
                    yield _sse_event('reply', {'text': fallback})
                    break

                if event.get('type') == 'text_delta':
                    delta = event.get('text') or ''
                    if not delta:
                        continue
                    reply_text += delta
                    report_text += delta

                    if in_report:
                        yield _sse_event('report', {'text': report_text, 'tab': report_tab})
                        continue

                    pending += delta
                    if _FORMAL_REPORT_START.search(pending):
                        # 认出了正式报告的第一节，寒暄部分就此丢弃
                        pending = bazi_report_validator.strip_report_preface(pending)
                    elif not (
                        len(pending) >= _PRELUDE_HOLD_CHARS and '\n' in pending
                        or len(pending) >= _PRELUDE_HOLD_HARD
                    ):
                        continue

                    if '#' in pending:
                        in_report = True
                    if not in_report:
                        yield _sse_event('reply', {'text': pending})
                    else:
                        yield _sse_event('report', {'text': report_text, 'tab': report_tab})
                    pending = ''

                elif event.get('type') == 'message_delta':
                    stop_reason = event.get('stop_reason', '')
                    if stop_reason == 'max_tokens':
                        yield _sse_event('reply', {'text': '\n\n⚠️ 报告因长度限制被截断，可输入"继续"获取后续内容。'})

        except (asyncio.CancelledError, GeneratorExit) as exc:
            # Starlette 在客户端断连时会直接取消响应任务（轮询探测竞争不过取消），
            # 取消同样视作 client_gone：先关闭上游并给账本记 cancelled，再原样重抛。
            client_gone = True
            _cancelled_exc = exc
        # v1.1 项 1：客户端已断连——停止烧上游 token，账本记 cancelled，半成品不发布、不发 done
        if client_gone:
            try:
                model_events.close()
            except Exception:  # noqa: BLE001
                pass
            try:
                upstream_events.close()
            except Exception:  # noqa: BLE001
                pass
            if request_id:
                try:
                    data_store.finish_model_request(request_id, 'cancelled', '客户端中断，模型流提前停止')
                except Exception as e:  # noqa: BLE001
                    logger.warning("Failed to mark model request cancelled for chart %s: %s", chart_id, e)
            if _cancelled_exc is not None:
                # Starlette 取消路径：清理完成后原样重抛，保持任务取消语义
                raise _cancelled_exc
            return

        if pending:
            pending = bazi_report_validator.strip_report_preface(pending) or pending
            if '#' in pending:
                in_report = True
            if not in_report:
                yield _sse_event('reply', {'text': pending})
            else:
                yield _sse_event('report', {'text': report_text, 'tab': report_tab})
            pending = ''

        # R-96 指正回归：校验提示统一随 report 事件走右侧 Markdown 渲染；气泡只留纯文本摘要，
        # 不再把 Markdown 符号倒进纯文本聊天气泡。
        validated_text = bazi_report_validator.strip_report_preface(report_text or reply_text)
        final_issues = bazi_report_validator.validate_report_claims(chart, validated_text)
        if final_issues:
            validation_note = bazi_report_validator.format_validation_note(final_issues)
            final_text = f"{validated_text}\n\n{validation_note}"
            yield _sse_event('report', {'text': final_text, 'tab': report_tab})
            yield _sse_event(
                'reply',
                {'text': '\n\n⚠️ 规则校验发现' + str(len(final_issues)) + '处待复核，详见右侧报告末尾「系统校验提示」。'},
            )
        else:
            final_text = validated_text

        analysis_id = None
        try:
            _client_id = data_store.get_client_for_chart(chart_id)
            analysis = data_store.save_analysis(
                client_id=_client_id,
                chart_id=chart_id,
                analysis_type='chat',
                topic=report_tab,
                question=message,
                ai_text=report_text or reply_text,
                structured_summary={'local_analysis': conclusions},
                report_tab=report_tab,
            )
            analysis_id = analysis.get('id')
            saved_model_output = None
            try:
                ai_cfg = claude_api.get_ai_config()
                input_hash = hashlib.sha256(
                    json.dumps({
                        'chart_id': chart_id,
                        'message': message,
                        'report_tab': report_tab,
                        'prompt_version': prompt_engine.prompt_version,
                        'reasoning_mode': reasoning_mode,
                        'memory_mode': memory_mode,
                    }, ensure_ascii=False, sort_keys=True).encode('utf-8')
                ).hexdigest()
                saved_model_output = data_store.save_model_output(
                    analysis_id=analysis_id,
                    chart_id=chart_id,
                    client_id=_client_id,
                    provider=ai_cfg.get('provider'),
                    model=ai_cfg.get('model'),
                    method='structured',
                    prompt_version=prompt_engine.prompt_version,
                    reasoning_protocol=prompt_engine.reasoning_protocol,
                    domain=report_tab,
                    question=message,
                    input_hash=input_hash,
                    raw_prompt=enriched_msg[:4000],
                    raw_output=report_text or reply_text,
                    parsed_answer=None,
                    structured_reasoning_json={
                        'local_analysis': conclusions,
                        'confidence': None,
                        'reasoning_mode': reasoning_mode,
                        'memory_mode': memory_mode,
                        'conversation_summary_id': conversation_summary_id,
                    },
                )
            except Exception as e:
                logger.warning("Failed to save model output for chart %s analysis %s: %s", chart_id, analysis_id, e, exc_info=True)
            if reasoning_mode == 'trusted':
                try:
                    import uuid
                    summary_text = _build_conversation_summary_text(
                        chart, message, report_text or reply_text, previous_summary=conversation_summary
                    )
                    source_ids = [saved_model_output.get('id')] if saved_model_output else []
                    data_store.save_conversation_summary(
                        id=f"sum_{uuid.uuid4().hex[:12]}",
                        chart_id=chart_id,
                        client_id=_client_id,
                        summary_type='trusted_advisor',
                        summary_text=summary_text,
                        key_facts_json=json.dumps([str(message)[:120]], ensure_ascii=False),
                        preference_json=json.dumps({'reasoning_mode': 'trusted', 'memory_mode': memory_mode}, ensure_ascii=False),
                        source_output_ids_json=json.dumps(source_ids, ensure_ascii=False),
                    )
                except Exception as e:
                    logger.warning("Failed to save conversation summary for chart %s: %s", chart_id, e, exc_info=True)
        except Exception:
            analysis_id = None

        if request_id:
            if stream_holder['completed']:
                _request_status = 'succeeded'
            elif stream_holder['error']:
                _request_status = 'failed'
            else:
                _request_status = 'unknown'
            try:
                data_store.finish_model_request(
                    request_id, _request_status, stream_holder['error']
                )
            except Exception as e:  # noqa: BLE001
                logger.warning("Failed to finish model request %s: %s", request_id, e)
        # 契约（P06/S5）：只有本次外部调用正常结束才发布；崩溃与响应未知必须留痕，
        # 半成品不得进入已发布档案。
        if archive_gate and final_text.strip() and stream_holder['completed']:
            try:
                published_archive = _publish_archive(
                    chart_id, archive_key, archive_factors, report_tab,
                    conclusions, final_text,
                    chart=chart,
                    evidence=[(r.get('id') or '', r.get('text', '')) for r in kb_results],
                    retrieval=kb_state,
                    chart_version=int((data_store.get_chart(chart_id) or {}).get('version') or 1),
                )
                archive_id = published_archive.get('id')
            except analysis_validator.ValidationRejected as e:
                # v1.1 项 2：拒收原因以中文写入 done 事件，前端徽标可点查看
                _validation_reasons = [
                    f'{issue.code}：{issue.message}' for issue in e.result.blocking
                ]
                logger.warning(
                    "Candidate rejected by validator for chart %s: %s",
                    chart_id, e.to_dict().get('blocking_codes'),
                )
            except data_store.ArchiveConflictError:
                existing = data_store.get_archive_by_condition(archive_key, status='published')
                archive_id = existing.get('id') if existing else None
            except archive_contract.ArchiveTransitionError as e:
                logger.warning("Archive validation failed for chart %s: %s", chart_id, e)
            except Exception as e:
                logger.warning("Failed to publish archive for chart %s: %s", chart_id, e, exc_info=True)
            finally:
                if inflight_is_owner:
                    _archive_inflight_end(archive_key)

        # 页面报告页与本次发布档案同源：内容即聊天归档文本，链接同一个 archive_id
        if archive_id and report_tab:
            try:
                data_store.save_report(chart_id, report_tab, final_text, archive_id=archive_id)
            except Exception as e:
                logger.warning("Failed to bind report tab %s to archive %s: %s", report_tab, archive_id, e)

        _kb_state = kb_state or {}
        _degrade_reasons = []
        if model_degrade.get('reason'):
            _degrade_reasons.append(model_degrade['reason'])
        if _kb_state.get('state') == 'failed':
            _degrade_reasons.append('知识检索失败')
        elif _kb_state.get('state') == 'empty':
            _degrade_reasons.append('知识检索为空')
        _degraded = '；'.join(_degrade_reasons)
        yield _sse_event('done', {
            'corrections': 0,
            'analysis_id': analysis_id,
            'archive_id': archive_id,
            'condition_key': archive_key,
            'reused': False,
            'chart_version': int((data_store.get_chart(chart_id) or {}).get('version') or 1),
            'degraded': _degraded,
            'validation_reasons': _validation_reasons,
            'conflict_note': _archive_conflict_note(data_store.get_archive(archive_id)) if archive_id else '',
        })

    async def event_stream():
        # S4 契约：无论正常结束、上游报错还是客户端中断，单飞登记都必须释放，
        # 否则同条件的后续请求会一直等一个永远不会发布的档案。
        try:
            async for _ev in _event_stream_impl():
                yield _ev
        finally:
            if inflight_is_owner and archive_key:
                _archive_inflight_end(archive_key)

    return StreamingResponse(event_stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


_WUXING_ALIASES = (
    ('金', 'jin'), ('木', 'mu'), ('水', 'shui'), ('火', 'huo'), ('土', 'tu'),
)


def _wuxing_counts(wuxing_stats):
    """按「中文键优先、拼音键兜底」取五行计数，同一五行只计一次（R-50）。

    返回 (counts, known)。known=False 表示这份统计里一个可用计数都没有，
    分母未知，调用方不得把它当成 0 份额，也不得据此判旺衰。
    """
    stats = wuxing_stats if isinstance(wuxing_stats, dict) else {}
    counts = {}
    known = False
    for zh, py in _WUXING_ALIASES:
        for key in (zh, py):
            value = stats.get(key)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                continue
            counts[zh] = value
            known = True
            break
        else:
            counts[zh] = 0
    return counts, known


def _format_share(ratio):
    """比率 → 百分比文本：保留一位小数，整数不补 .0（R-50 修正整数截断）。"""
    text = f'{ratio * 100:.1f}'
    return (text[:-2] if text.endswith('.0') else text) + '%'


def _generate_fallback(chart):
    """Fallback analysis when API is unavailable.

    R-50：只陈述可复算的计数事实（日主所属五行占五行计数的比例）。
    旺衰需要同一档案版本下已校验的结论，这里没有，故不判旺衰。
    """
    dm = chart.get('day_master') or {}
    gan = dm.get('gan', '') if isinstance(dm, dict) else str(dm)
    wu = dm.get('wuxing', '') if isinstance(dm, dict) else ''
    counts, known = _wuxing_counts(chart.get('wuxing_stats'))
    total = sum(counts.values())
    head = (
        '\n\n⚠️ AI 服务暂不可用。请检查 DEEPSEEK_API_KEY / ANTHROPIC_API_KEY 是否已配置、'
        'Key 是否有效、账户余额/额度是否可用，以及当前后端进程是否能访问模型 API。'
    )
    if known and total > 0 and wu in counts:
        body = (
            f'\n\n**本地分析**: 日主{gan}{wu}，日主所属五行的计数占比 '
            f'{_format_share(counts[wu] / total)}'
            f'（{wu} {counts[wu]} / 五行计数合计 {total}）。'
        )
    else:
        body = (
            f'\n\n**本地分析**: 日主{gan}{wu}，五行统计缺分母或为空，'
            f'占比与旺衰均记为「资料不足」。'
        )
    tail = '\n\n请修复 AI 服务连接后重试，以获取更深入的报告。'
    return head + body + tail


@app.get("/api/kb/search")
def kb_search(q: str = Query(..., description="Search query"), top: int = Query(10, ge=1, le=50)):
    """知识库检索 — search gejue, shensha, nayin, etc."""
    kb = _get_kb()
    try:
        results = kb.fulltext_search(q, top)
    except Exception as exc:  # noqa: BLE001 - R-68: missing KB must be distinguishable
        if getattr(exc, 'knowledge_base_unavailable', False):
            raise HTTPException(status_code=503, detail={
                'error': 'knowledge_base_unavailable', 'message': str(exc)}) from exc
        raise
    finally:
        kb.close()
    return {'query': q, 'count': len(results), 'results': results}

@app.get("/api/kb/stats")
def kb_stats():
    """知识库统计"""
    kb = _get_kb()
    try:
        stats = kb.stats()
    except Exception as exc:  # noqa: BLE001 - R-68: missing KB must be distinguishable
        if getattr(exc, 'knowledge_base_unavailable', False):
            raise HTTPException(status_code=503, detail={
                'error': 'knowledge_base_unavailable', 'message': str(exc)}) from exc
        raise
    finally:
        kb.close()
    return stats

# ============================================================
# MAIN
# ============================================================

if __name__ == '__main__':
    import uvicorn
    logger.info(f'Starting BaZi Analysis API on http://localhost:{API_PORT}')
    logger.info(f'Swagger UI: http://localhost:{API_PORT}/docs')
    uvicorn.run(app, host=API_HOST, port=API_PORT)
