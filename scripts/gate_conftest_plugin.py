"""Gate conftest plugin — injected by clean_workspace_gate as snapshot-root conftest.py.

Records gate evidence as JSONL events: runtime records (per pytest process),
collection nodeids, per-phase runtest reports, backend bridge/builtin calls,
and the plugin inventory (classified gate-side, not self-reported).

Injection-time substitution: __GATE_EVENTS_PATH__ is replaced with the
instance-dir events path by the gate before writing this file as conftest.py.
"""
from __future__ import annotations

import functools
import hashlib
import json
import os
import subprocess
import sys

EVENTS_PATH = r"__GATE_EVENTS_PATH__"

_state = {
    "current": {},          # {"nodeid": str, "run_index": int} for the test in progress
    "counters": {},         # nodeid -> execution instance counter
}


def _sha256_file(path):
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except OSError:
        return None


_ENV_FP_EXCLUDED = {"PYTEST_VERSION", "PYTEST_CURRENT_TEST"}


def _env_fingerprint():
    # pytest injects PYTEST_VERSION into its own process environment; it is
    # deterministic given the pinned pytest version and carries no drift
    # signal, so it is excluded to keep probe/session fingerprints comparable.
    items = sorted(f"{k}={v}" for k, v in os.environ.items()
                   if k not in _ENV_FP_EXCLUDED)
    return hashlib.sha256("\n".join(items).encode("utf-8")).hexdigest()


def _emit(record):
    with open(EVENTS_PATH, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")


def _plugin_module_path(plugin) -> str | None:
    path = getattr(plugin, "__file__", None)
    if path:
        return path
    # plugin may be an instance: resolve its (or its class's) module name
    for mod_name in (getattr(plugin, "__module__", None),
                     getattr(type(plugin), "__module__", None)):
        if isinstance(mod_name, str):
            mod = sys.modules.get(mod_name)
            path = getattr(mod, "__file__", None) if mod is not None else None
            if path:
                return path
    return None


def _plugin_inventory(config):
    out, blocked = [], []
    for name, plugin in config.pluginmanager.list_name_plugin():
        if plugin is None:
            # blocked or autoload-disabled entry: name marker only, not a
            # loaded plugin — nothing to classify, recorded for transparency.
            blocked.append(str(name))
            continue
        path = _plugin_module_path(plugin)
        version = None
        for cand in {str(name), str(name).replace("-", "_"), str(name).replace("_", "-")}:
            version = importlib_metadata_version(cand)
            if version:
                break
        out.append({"name": str(name), "module_path": path, "version": version})
    out.sort(key=lambda p: (p["name"], p["module_path"] or ""))
    return out, sorted(blocked)


def importlib_metadata_version(name):
    import importlib.metadata as im
    try:
        return im.version(name)
    except Exception:
        return None


_BACKEND_PROBES = {
    "lunar_calendar": {
        "attr": "_IZTRO_PYTHON",
        "package": "iztro_py",
        "bridge_rel": ("utils", "calendar.py"),
        "wrap": ("_call_iztro", ("_builtin_solar_to_lunar", "_builtin_lunar_to_solar")),
    }
}


def _backend_self_report(python_exe, package, bridge_rel):
    probe = (
        "import json,hashlib,pathlib,importlib.metadata as m,%(pkg)s;"
        "p=pathlib.Path(%(pkg)s.__file__).parent.joinpath(*%(rel)r);"
        "print(json.dumps({'iztro_version':m.version('%(pkg)s'),"
        "'bridge_module_sha256':hashlib.sha256(p.read_bytes()).hexdigest()}))"
        % {"pkg": package, "rel": list(bridge_rel)}
    )
    try:
        r = subprocess.run([python_exe, "-c", probe], capture_output=True, timeout=30,
                           env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        if r.returncode == 0 and r.stdout.strip():
            d = json.loads(r.stdout.decode("utf-8").strip())
            d["iztro_available"] = True
            return d
    except Exception:
        pass
    return {"iztro_available": False, "iztro_version": None, "bridge_module_sha256": None}


def _current_nodeid():
    return _state["current"].get("nodeid")


def _current_run_index():
    return _state["current"].get("run_index")


def _instrument_backends():
    resolutions = {}
    for mod_name, spec in _BACKEND_PROBES.items():
        try:
            mod = __import__(mod_name)
        except Exception:
            resolutions[mod_name] = {"importable": False}
            continue
        backend_python = getattr(mod, spec["attr"], None)
        info = {"importable": True, "backend_python": backend_python,
                "backend_exe_sha256": _sha256_file(backend_python) if backend_python else None}
        if backend_python:
            info.update(_backend_self_report(backend_python, spec["package"], spec["bridge_rel"]))
        else:
            info.update({"iztro_available": False, "iztro_version": None,
                         "bridge_module_sha256": None})
        info["wrap_enabled"] = True
        bridge_name, builtin_names = spec["wrap"]
        orig_bridge = getattr(mod, bridge_name, None)
        if callable(orig_bridge):
            @functools.wraps(orig_bridge)
            def bridge_wrapped(op, *args, _orig=orig_bridge, _mod=mod, _attr=spec["attr"], _opmod=mod_name, **kwargs):
                if getattr(_mod, _attr, None) is None:
                    _emit({"type": "backend_call", "module": _opmod, "nodeid": _current_nodeid(),
                           "run_index": _current_run_index(),
                           "op": op, "bridge_status": "not_attempted", "backend_used": None})
                    return None
                result = _orig(op, *args, **kwargs)
                _emit({"type": "backend_call", "module": _opmod, "nodeid": _current_nodeid(),
                       "run_index": _current_run_index(),
                       "op": op, "bridge_status": "succeeded" if result is not None else "failed",
                       "backend_used": "iztro" if result is not None else None})
                return result
            setattr(mod, bridge_name, bridge_wrapped)
        for bname in builtin_names:
            orig_builtin = getattr(mod, bname, None)
            if not callable(orig_builtin):
                continue

            @functools.wraps(orig_builtin)
            def builtin_wrapped(*args, _orig=orig_builtin, _bname=bname, _opmod=mod_name, **kwargs):
                _emit({"type": "backend_call", "module": _opmod, "nodeid": _current_nodeid(),
                       "run_index": _current_run_index(),
                       "op": _bname, "backend_used": "builtin"})
                return _orig(*args, **kwargs)
            setattr(mod, bname, builtin_wrapped)
        resolutions[mod_name] = info
    return resolutions


def pytest_sessionstart(session):
    config = session.config
    backend = _instrument_backends()
    loaded, blocked = _plugin_inventory(config)
    rec = {
        "type": "runtime_record",
        "sys_executable": sys.executable,
        "exe_sha256": _sha256_file(sys.executable),
        "python_version": sys.version.split()[0],
        "pytest_version": __import__("pytest").__version__,
        "env_fingerprint": _env_fingerprint(),
        "loaded_plugins": loaded,
        "blocked_plugins": blocked,
        "gate_plugin": {"path": os.path.abspath(__file__), "sha256": _sha256_file(__file__), "loaded": True},
        "timeout_option_registered": hasattr(config.option, "timeout"),
        "backend_resolution": backend,
    }
    _emit(rec)


def pytest_collection_modifyitems(session, config, items):
    _emit({"type": "collection", "nodeids": [it.nodeid for it in items]})


def pytest_collectreport(report):
    if report.outcome != "passed":
        _emit({"type": "collect_report", "nodeid": getattr(report, "nodeid", None),
               "outcome": report.outcome})


def pytest_runtest_setup(item):
    _state["current"] = {"nodeid": item.nodeid,
                         "run_index": _state["counters"].get(item.nodeid, 0) + 1}


def pytest_runtest_logreport(report):
    if report.when == "setup":
        _state["counters"][report.nodeid] = _state["counters"].get(report.nodeid, 0) + 1
        _state["current"] = {"nodeid": report.nodeid, "run_index": _state["counters"][report.nodeid]}
    run_index = _state["counters"].get(report.nodeid, 1)
    _emit({"type": "report", "nodeid": report.nodeid, "when": report.when,
           "outcome": report.outcome, "run_index": run_index,
           "wasxfail": bool(getattr(report, "wasxfail", None))})
    if report.when == "teardown":
        _state["current"] = {}


def pytest_sessionfinish(session, exitstatus):
    _emit({"type": "session_finish", "exitstatus": int(exitstatus)})
