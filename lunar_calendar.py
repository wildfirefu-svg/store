"""Chinese lunar calendar conversion — iztro_py is the only backend (D01/R1).

D01 裁定：首版统一 iztro_py（钉定基线 0.3.5），只使用应用自身解释器，不再探测/回落其他解释器；
转换失败必须显式失败（LunarConversionError），不得静默返回原值或内置近似结果。
R1 退役（2026-10-23 裁定）：内置 1900-2100 年表与算法已删除，`_ALLOW_BUILTIN_FALLBACK`
开关一并移除——iztro 不可用/失败即抛 LunarConversionError，无任何回退路径。
"""
import sys

_IZTRO_IMPORT_ERROR: Exception | None = None
try:
    from iztro_py.utils.calendar import lunar_to_solar as _iztro_lunar_to_solar
    from iztro_py.utils.calendar import solar_to_lunar as _iztro_solar_to_lunar
except Exception as _exc:  # 依赖缺失必须在转换时显式失败，不能静默降级（D01）
    _iztro_lunar_to_solar = None
    _iztro_solar_to_lunar = None
    _IZTRO_IMPORT_ERROR = _exc

# 兼容 scripts/gate_conftest_plugin.py 的后端探针；D01 后固定为应用自身解释器。
# 测试可将其置 None 模拟后端不可用（fail-closed 负例），生产路径恒为 sys.executable。
_IZTRO_PYTHON = sys.executable if _iztro_solar_to_lunar is not None else None


class LunarConversionError(Exception):
    """农历转换失败的结构化错误（REST API / MCP / 桌面端统一口径，D01）。"""

    def __init__(self, operation: str, arguments: tuple, reason: str):
        self.operation = operation
        self.arguments = arguments
        self.reason = reason
        super().__init__(f'lunar {operation}{arguments} failed: {reason}')

    def to_dict(self) -> dict:
        return {
            'code': 'lunar_conversion_failed',
            'operation': self.operation,
            'arguments': list(self.arguments),
            'reason': self.reason,
        }

# ── iztro 调用（进程内，D01：应用自身解释器，不再 spawn 子进程）───────────

def _backend_failure_reason() -> str:
    if _iztro_solar_to_lunar is None:
        if _IZTRO_IMPORT_ERROR is not None:
            return f'iztro_py unavailable: {_IZTRO_IMPORT_ERROR!r}'
        return 'iztro_py binding missing'
    return 'iztro_py returned no result'


def _call_iztro(op, *args):
    """Call iztro in-process. Returns parsed dict or None on failure.

    _IZTRO_PYTHON 是本模块唯一的后端开关：None 表示后端不可用（fail-closed），
    生产默认等于 sys.executable。R1 后没有内置回退，None/失败一律抛错。
    """
    if _iztro_solar_to_lunar is None or _IZTRO_PYTHON is None:
        return None
    try:
        if op == 's2l':
            year, month, day = int(args[0]), int(args[1]), int(args[2])
            l = _iztro_solar_to_lunar(year, month, day, False)
            return {'ly': l.year, 'lm': l.month, 'ld': l.day, 'leap': l.is_leap_month}
        if op == 'l2s':
            lunar_year, lunar_month, lunar_day = int(args[0]), int(args[1]), int(args[2])
            is_leap = args[3] if len(args) > 3 else False
            if isinstance(is_leap, str):
                is_leap = is_leap.strip().lower() == 'true'
            sy, sm, sd = _iztro_lunar_to_solar(lunar_year, lunar_month, lunar_day, bool(is_leap))
            return {'sy': sy, 'sm': sm, 'sd': sd}
    except Exception:
        return None
    return None


def solar_to_lunar(year, month, day):
    """Convert solar date → (lunar_year, lunar_month, lunar_day, is_leap)."""
    r = _call_iztro("s2l", year, month, day)
    if r:
        return (r["ly"], r["lm"], r["ld"], r.get("leap", False))
    raise LunarConversionError("solar_to_lunar", (year, month, day), _backend_failure_reason())


def lunar_to_solar(lunar_year, lunar_month, lunar_day, is_leap=False):
    """Convert lunar date → (solar_year, solar_month, solar_day)."""
    r = _call_iztro("l2s", lunar_year, lunar_month, lunar_day, is_leap)
    if r:
        return (r["sy"], r["sm"], r["sd"])
    raise LunarConversionError(
        "lunar_to_solar", (lunar_year, lunar_month, lunar_day, is_leap),
        _backend_failure_reason())
