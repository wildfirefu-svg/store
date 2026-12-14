#!/usr/bin/env python3
"""
BaZi MCP Server — expose BaZi analysis tools via Model Context Protocol.

Supported transports:
    stdio  — for Claude Desktop / any MCP stdio client (default)
    sse    — HTTP SSE transport for remote clients

Usage:
    python mcp_server.py                      # stdio
    python mcp_server.py --transport sse      # SSE on http://127.0.0.1:8001/sse（仅回环）
"""

import argparse
import hmac
import importlib.util
import ipaddress
import json
import logging
import os
import re
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import LOG_FILE, LOG_LEVEL, MCP_HOST, MCP_PORT

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    filename=LOG_FILE or None,
)
logger = logging.getLogger('mcp')

from mcp.server.fastmcp import FastMCP

from bazi_calculator import (
    LOCATION_NOT_PROVIDED,
    calculate_true_solar_time,
    compare_charts,
    compute_chart,
)
from lunar_calendar import LunarConversionError

# ---------------------------------------------------------------------------
mcp = FastMCP("bazi-server")

# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

# D09（Round 193 T9 裁定）：正式产品支持域 1900–2100。节气表额外生成
# 1899/2101 仅用于起运跨年查询缓冲，不构成正式排盘支持域。
SUPPORTED_YEAR_MIN = 1900
SUPPORTED_YEAR_MAX = 2100
_FIELD_RANGES = {
    'month': (1, 12),
    'day': (1, 31),
    'hour': (0, 23),
    'minute': (0, 59),
}


def _reject_out_of_domain(year, month, day, hour, minute):
    """越界输入在计算/落库前 fail-closed，返回带 code/min/max 的机读错误。

    与 REST 的 HTTP 422 形式不同，但有效范围与「不得静默出正式盘」一致；
    库层 `compute_chart` 仍可算历史日期（研究计算/准确性套件），
    正式排盘入口（MCP/API）统一在此拦截。
    """
    problems = []
    if not (SUPPORTED_YEAR_MIN <= year <= SUPPORTED_YEAR_MAX):
        problems.append({'field': 'year', 'value': year,
                         'min': SUPPORTED_YEAR_MIN, 'max': SUPPORTED_YEAR_MAX})
    for field, value in (('month', month), ('day', day), ('hour', hour), ('minute', minute)):
        low, high = _FIELD_RANGES[field]
        if not (low <= value <= high):
            problems.append({'field': field, 'value': value, 'min': low, 'max': high})
    if not problems:
        try:
            date(year, month, day)
        except ValueError:
            problems.append({'field': 'date',
                             'value': f'{year:04d}-{month:02d}-{day:02d}',
                             'min': None, 'max': None,
                             'reason': 'invalid_calendar_date'})
    if not problems:
        return
    raise ValueError(json.dumps({
        'code': 'out_of_domain',
        'problems': problems,
        'message': (f'出生资料超出支持域 {SUPPORTED_YEAR_MIN}–{SUPPORTED_YEAR_MAX}'
                    '（1899/2101 仅为节气/起运缓冲，不属正式支持域）'),
    }, ensure_ascii=False))


_VALID_GENDERS = ("male", "female")


def _validate_gender(gender) -> str:
    """R-75：性别输入与 REST 422 同口径，拒绝任意非 male/female 值被静默当作女命。"""
    normalized = str(gender).strip().lower() if isinstance(gender, str) else ""
    if normalized not in _VALID_GENDERS:
        raise ValueError(json.dumps({
            'code': 'invalid_gender',
            'field': 'gender',
            'value': gender,
            'allowed': list(_VALID_GENDERS),
            'message': f"性别参数无效：{gender!r}（仅支持 'male' 或 'female'）",
        }, ensure_ascii=False))
    return normalized


def _calc_chart(year, month, day, hour=0, minute=0, gender="male", location=None,
                use_solar_time=False, time_basis=None):
    _reject_out_of_domain(year, month, day, hour, minute)
    gender = _validate_gender(gender)
    try:
        # D11：MCP 与 REST 同口径 —— 民用时间默认服务端校正，已校正时显式跳过
        return compute_chart(year, month, day, hour, minute, gender, location,
                             use_solar_time=use_solar_time, time_basis=time_basis)
    except LunarConversionError as e:
        # D01：与 REST API 同口径的结构化错误（MCP 以 isError 文本回传）
        raise RuntimeError(json.dumps(e.to_dict(), ensure_ascii=False)) from e


_tool_cache = {}

def _import_tool(module_name, file_path):
    if module_name in _tool_cache:
        return _tool_cache[module_name]
    # 与被测模块同目录（knowledge-base/）的裸 import（如 name_wuxing_data）需要该目录在 sys.path
    parent_dir = os.path.dirname(os.path.abspath(file_path))
    if parent_dir not in sys.path:
        sys.path.insert(0, parent_dir)
    spec = importlib.util.spec_from_file_location(module_name, file_path)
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

# ---------------------------------------------------------------------------
# tools
# ---------------------------------------------------------------------------

@mcp.tool()
def bazi_paipan(
    year: int,
    month: int,
    day: int,
    hour: int = 0,
    minute: int = 0,
    gender: str = "male",
    location: str | None = None,
    use_solar_time: bool = False,
    time_basis: str | None = None,
) -> str:
    """排盘 — 根据出生信息计算完整八字命盘。

    返回四柱（年柱/月柱/日柱/时柱）、日主、十神、大运、神煞、
    紫微斗数、五运六气、五行统计、流年、真太阳时校正等信息。
    """
    chart = _calc_chart(year, month, day, hour, minute, gender, location,
                        use_solar_time=use_solar_time, time_basis=time_basis)
    return json.dumps(chart, ensure_ascii=False, indent=2)


@mcp.tool()
def bazi_true_solar_time(
    year: int,
    month: int,
    day: int,
    hour: int = 0,
    minute: int = 0,
    location: str | None = None,
) -> str:
    """真太阳时校正 — 将北京时间转换为出生地的真太阳时。

    返回校正后的时间和校正量。八字排盘前应先做真太阳时校正。
    """
    lookup_location = (str(location) if location not in (None, "") else
                       LOCATION_NOT_PROVIDED)
    true_solar = calculate_true_solar_time(hour, minute, lookup_location, month)
    adj_h, adj_m, adj_minutes, method, day_offset = true_solar
    result = {
        'original': f'{hour:02d}:{minute:02d}',
        'adjusted': f'{adj_h:02d}:{adj_m:02d}',
        'offset_minutes': adj_minutes,
        'method': method,
        'day_offset': day_offset,
        'location': location,
        'date': f'{year:04d}-{month:02d}-{day:02d}',
    }
    return json.dumps(result, ensure_ascii=False, indent=2)


@mcp.tool()
def bazi_zeri(
    year: int,
    month: int,
    day: int,
    hour: int = 0,
    minute: int = 0,
    gender: str = "male",
    location: str | None = None,
    target_year: int | None = None,
    target_month: int | None = None,
    purpose: str = "通用",
    top_n: int = 5,
    xishen: str = "",
) -> str:
    """择日 — 根据八字命盘选取吉日。

    针对特定用途（结婚/开业/出行/搬家/通用），结合命盘喜忌选出最有利的日期。
    可选参数 xishen 指定喜用神（如"金,水"），留空则自动推断。
    """
    chart = _calc_chart(year, month, day, hour, minute, gender, location)
    zeri = _get_zeri()

    target_year = target_year or date.today().year
    target_month = target_month or date.today().month
    xishen_list = [x.strip() for x in xishen.split(',') if x.strip()] if xishen else None

    dates = zeri.find_good_dates(target_year, target_month, purpose, top_n, chart, xishen_list)
    return json.dumps({
        'purpose': purpose,
        'target_year': target_year,
        'target_month': target_month,
        'dates': dates,
    }, ensure_ascii=False, indent=2)


@mcp.tool()
def bazi_liunian(
    year: int,
    month: int,
    day: int,
    hour: int = 0,
    minute: int = 0,
    gender: str = "male",
    location: str | None = None,
    target_year: int | None = None,
) -> str:
    """流年日历 — 生成全年12个月的运势日历。

    为每个月分析事业/财运/感情/健康评分及宜忌建议。
    """
    chart = _calc_chart(year, month, day, hour, minute, gender, location)
    lc = _get_liunian()
    target_year = target_year or date.today().year

    cal = lc.generate_year_calendar(
        year, month, day, hour, gender, target_year, chart
    )
    return json.dumps(cal, ensure_ascii=False, indent=2)


@mcp.tool()
def bazi_name_eval(
    year: int,
    month: int,
    day: int,
    hour: int = 0,
    minute: int = 0,
    gender: str = "male",
    location: str | None = None,
    name: str = "",
) -> str:
    """名字评测 — 评估姓名对八字命盘的匹配度。

    分析五格数理、三才配置、五行匹配、音律、字义等维度，
    给出综合评分和改进建议。name 为完整姓名（含姓氏）。
    """
    if len(name) < 2:
        return json.dumps({'error': '请提供完整姓名（含姓氏），至少两个字'}, ensure_ascii=False)

    chart = _calc_chart(year, month, day, hour, minute, gender, location)
    na = _get_name_analysis()
    surname = name[0]
    given_name = name[1:]
    result = na.evaluate_name(surname, given_name, chart, gender)
    return json.dumps(result, ensure_ascii=False, indent=2)


@mcp.tool()
def bazi_name_gen(
    year: int,
    month: int,
    day: int,
    hour: int = 0,
    minute: int = 0,
    gender: str = "male",
    location: str | None = None,
    surname: str = "张",
    top_n: int = 5,
) -> str:
    """取名推荐 — 根据八字命盘喜用神推荐吉利名字。

    分析日主强弱和喜用神，从字库中筛选五行匹配、数理吉利的名字组合。
    """
    chart = _calc_chart(year, month, day, hour, minute, gender, location)
    na = _get_name_analysis()
    names = na.generate_names(surname, chart, gender, top_n)
    result = {
        'surname': surname,
        'gender': gender,
        'count': len(names) if isinstance(names, list) else 0,
        'names': names if isinstance(names, list) else [],
    }
    return json.dumps(result, ensure_ascii=False, indent=2)


@mcp.tool()
def bazi_case_search(
    year: int,
    month: int,
    day: int,
    hour: int = 0,
    minute: int = 0,
    gender: str = "male",
    location: str | None = None,
    top_n: int = 5,
) -> str:
    """案例检索 — 在案例库中搜索与当前命盘最相似的历史案例。

    按日主、五行结构、格局等特征进行匹配，返回相似案例供参考。
    """
    import tempfile
    chart = _calc_chart(year, month, day, hour, minute, gender, location)

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
        json.dump(chart, f, ensure_ascii=False)
        tmp = f.name

    try:
        cr = _get_case_retrieval()
        if hasattr(cr, 'CaseRetriever'):
            retriever = cr.CaseRetriever()
            results = retriever.retrieve(tmp, top_n, mode='auto')
        else:
            features = cr.extract_case_features(tmp)
            results = cr.simple_match(features, top_n)
        return json.dumps(results, ensure_ascii=False, indent=2)
    finally:
        os.unlink(tmp)


@mcp.tool()
def bazi_kb_search(query: str, top: int = 10) -> str:
    """知识库检索 — 搜索八字知识库（歌诀、神煞、纳音、基础理论等）。

    支持全文搜索，返回相关知识和出处。
    """
    kb = _get_kb()
    results = kb.fulltext_search(query, top)
    kb.close()
    return json.dumps({
        'query': query,
        'count': len(results),
        'results': results,
    }, ensure_ascii=False, indent=2)


@mcp.tool()
def bazi_kb_stats() -> str:
    """知识库统计 — 返回八字知识库的整体统计信息。"""
    kb = _get_kb()
    stats = kb.stats()
    kb.close()
    return json.dumps(stats, ensure_ascii=False, indent=2)


@mcp.tool()
def bazi_compare(
    year1: int, month1: int, day1: int, hour1: int = 0, minute1: int = 0,
    gender1: str = "male", location1: str | None = None,
    year2: int = 0, month2: int = 0, day2: int = 0, hour2: int = 0, minute2: int = 0,
    gender2: str = "male", location2: str | None = None,
) -> str:
    """通用命盘对比 — 多维度比较两个八字命盘。

    对比五行分布、日主关系、纳音关系、神煞交集、大运阶段、紫微斗数等维度。
    不限合婚用途，可用于合作伙伴、亲子关系等任意两人命盘的对比分析。

    需要提供两个人的完整出生信息。
    """
    c1 = _calc_chart(year1, month1, day1, hour1, minute1, gender1, location1)
    c2 = _calc_chart(year2, month2, day2, hour2, minute2, gender2, location2)
    result = compare_charts(c1, c2)
    return json.dumps(result, ensure_ascii=False, indent=2)

# ---------------------------------------------------------------------------
# entry
# ---------------------------------------------------------------------------

_LOOPBACK_ALIASES = {'localhost': '127.0.0.1', 'ip6-localhost': '127.0.0.1'}


def resolve_sse_host(raw):
    """把 BAZI_MCP_HOST 归一为可绑定的本机回环地址（R-28）。

    本地首版的 MCP SSE 只接受回环：``localhost`` 归一为 ``127.0.0.1``，
    ``127.0.0.0/8`` 与 ``::1`` 原样返回；空值、通配地址、局域网地址与
    任意主机名在**开始监听之前**直接拒绝。远程 MCP 属新需求，另行设计。
    """
    host = (raw or '').strip()
    if not host:
        raise SystemExit(
            'BAZI_MCP_HOST 为空：MCP SSE 只接受本机回环地址（默认 127.0.0.1）'
        )
    if not re.fullmatch(r'[A-Za-z0-9._:-]+', host):
        raise SystemExit(f'BAZI_MCP_HOST 非法：{host!r}')
    lowered = host.lower()
    if lowered in _LOOPBACK_ALIASES:
        return _LOOPBACK_ALIASES[lowered]
    if lowered == '::1':
        return '::1'
    try:
        addr = ipaddress.ip_address(lowered)
    except ValueError:
        raise SystemExit(
            f'BAZI_MCP_HOST={host!r} 不是本机回环地址：MCP SSE 只监听回环，'
            '主机名/通配/局域网地址在启动前即拒绝（远程 MCP 需另行设计与授权）'
        )
    if addr.is_loopback:
        return str(addr)
    raise SystemExit(
        f'BAZI_MCP_HOST={host!r} 不是本机回环地址：MCP SSE 只监听回环，'
        '主机名/通配/局域网地址在启动前即拒绝（远程 MCP 需另行设计与授权）'
    )


def _load_auth_key(key_file=None) -> str:
    """读取服务鉴权 key，与 api_server 同口径：env BAZI_API_KEY 优先，
    其次本目录 .bazi_api_key；两者皆空 = 不启用鉴权（R-28）。"""
    key = os.environ.get('BAZI_API_KEY', '')
    if key:
        return key
    if key_file is None:
        key_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.bazi_api_key')
    try:
        with open(key_file, 'r') as f:
            return f.read().strip()
    except FileNotFoundError:
        return ''


class _BearerAuthMiddleware:
    """BAZI_API_KEY 非空时对 SSE 端点强制 Bearer 鉴权（R-28）。

    纯 ASGI 中间件，包住 ``mcp.sse_app()``：``/sse`` 与 ``/messages`` 前缀要求
    ``Authorization: Bearer <key>``（``hmac.compare_digest`` 恒时比较），缺失或
    错误一律 401 + ``WWW-Authenticate: Bearer``；key 为空时透明放行，与 REST
    侧「BAZI_API_KEY 为空即不启用鉴权」同一口径。
    """

    def __init__(self, app, key):
        self.app = app
        self.key = key

    async def __call__(self, scope, receive, send):
        if scope.get('type') != 'http' or not self.key:
            await self.app(scope, receive, send)
            return
        path = scope.get('path') or ''
        if not (path == '/sse' or path.startswith('/messages')):
            await self.app(scope, receive, send)
            return
        candidate = ''
        for name, value in scope.get('headers') or []:
            if name.decode('latin-1').lower() == 'authorization':
                auth = value.decode('latin-1')
                if auth[:7].lower() == 'bearer ':
                    candidate = auth[7:].strip()
                break
        if candidate and hmac.compare_digest(candidate, self.key):
            await self.app(scope, receive, send)
            return
        body = json.dumps(
            {'error': 'unauthorized', 'message': '需要有效的 Bearer API Key。'},
            ensure_ascii=False,
        ).encode('utf-8')
        await send({
            'type': 'http.response.start',
            'status': 401,
            'headers': [
                (b'content-type', b'application/json'),
                (b'www-authenticate', b'Bearer'),
                (b'content-length', str(len(body)).encode('latin-1')),
            ],
        })
        await send({'type': 'http.response.body', 'body': body})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='BaZi MCP Server')
    parser.add_argument(
        '--transport', choices=['stdio', 'sse'], default='stdio',
        help='Transport protocol (default: stdio)'
    )
    parser.add_argument(
        '--port', type=int, default=MCP_PORT,
        help=f'SSE listen port (default: {MCP_PORT})'
    )
    args = parser.parse_args()

    if args.transport == 'sse':
        host = resolve_sse_host(MCP_HOST)
        key = _load_auth_key()
        if key:
            logger.info('MCP SSE 已启用 Bearer 鉴权（BAZI_API_KEY 非空）：/sse 与 /messages/ 需 Authorization: Bearer <key>')
        logger.info('MCP SSE listening on http://%s:%s/sse（仅本机回环）', host, args.port)
        mcp.settings.host = host
        mcp.settings.port = args.port
        app = _BearerAuthMiddleware(mcp.sse_app(), key)
        import uvicorn
        uvicorn.run(app, host=host, port=args.port)
    else:
        mcp.run(transport='stdio')
