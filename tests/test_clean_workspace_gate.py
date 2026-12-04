"""protocol_test TDD suite for scripts/clean_workspace_gate.py (+ gate plugin).

Every negative case in the A1.5 failure matrix must actually fire the
corresponding gate refusal/invalid verdict — not merely be reachable in
theory. All receipts produced here must keep authoritative_merge_gate=false
unless the test explicitly exercises the formal flag.

Fixtures build temporary git repos only; nothing touches the project repo.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import clean_workspace_gate as g


# ------------------------------------------------------------------ helpers

def _git(repo: Path, *args: str, check: bool = True) -> bytes:
    base = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t"]
    r = subprocess.run(base + list(args), capture_output=True)
    if check and r.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} rc={r.returncode}: {r.stderr!r}")
    return r.stdout


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


PASS_SUITE = '''
import pytest

def test_alpha():
    assert True

def test_beta():
    assert 1 + 1 == 2

@pytest.mark.parametrize("x", [1, 2], ids=["one", "two"])
def test_param(x):
    assert x in (1, 2)
'''

FAIL_SUITE = '''
def test_alpha():
    assert True

def test_beta_fails():
    assert False, "deliberate failure"
'''

MIXED_SUITE = '''
import pytest

def test_pass():
    pass

def test_fail():
    assert False

def test_skip():
    pytest.skip("plain skip")

@pytest.mark.xfail(reason="known bug")
def test_xfail():
    assert False

@pytest.fixture
def skippy():
    pytest.skip("skip in setup")

def test_setup_skip(skippy):
    pass

@pytest.fixture
def bad_teardown():
    yield
    raise RuntimeError("teardown boom")

def test_teardown_fail(bad_teardown):
    pass

@pytest.fixture
def bad_teardown2():
    yield
    raise RuntimeError("teardown boom2")

def test_double_fail(bad_teardown2):
    assert False

@pytest.mark.parametrize("x", [1, 2], ids=["one", "two"])
def test_param(x):
    assert x > 0

@pytest.fixture
def bad_teardown3():
    yield
    raise RuntimeError("teardown boom3")

def test_call_skip_teardown_fail(bad_teardown3):
    pytest.skip("skip in call, teardown fails")

@pytest.fixture
def bad_teardown4():
    yield
    raise RuntimeError("teardown boom4")

def test_setup_skip_teardown_fail(bad_teardown4, skippy):
    pass

@pytest.fixture
def bad_setup():
    raise RuntimeError("setup boom")
    yield

def test_setup_fail(bad_setup):
    pass

@pytest.fixture
def bad_teardown5():
    yield
    raise RuntimeError("teardown boom5")

def test_setup_fail_teardown_fail(bad_teardown5, bad_setup):
    pass
'''

LUNAR_MODULE = '''
import sys

_IZTRO_PYTHON = {iztro!r}


def _call_iztro(op, *args):
    if _IZTRO_PYTHON is None:
        return None
    return None  # bridge call always fails at runtime


def _builtin_solar_to_lunar(y, m, d):
    return ("builtin", y, m, d)


def _builtin_lunar_to_solar(ly, lm, ld, leap=False):
    return ("builtin_s", ly, lm, ld)


def solar_to_lunar(y, m, d):
    r = _call_iztro("s2l", y, m, d)
    if r:
        return (r["ly"], 1, 1, False)
    return _builtin_solar_to_lunar(y, m, d)
'''

LUNAR_TEST = '''
import lunar_calendar


def test_lunar_calls_backend():
    assert lunar_calendar.solar_to_lunar(2000, 1, 1)[0] == "builtin"
'''

LUNAR_TEST_NO_CALL = '''
def test_lunar_no_call():
    assert True
'''

LUNAR_MODULE_OK = '''
import sys

_IZTRO_PYTHON = {iztro!r}


def _call_iztro(op, *args, **kwargs):
    if _IZTRO_PYTHON is None:
        return None
    return {{"ly": 2000, "lm": 1, "ld": 1, "leap": False}}


def _builtin_solar_to_lunar(y, m, d):
    return ("builtin", y, m, d)


def _builtin_lunar_to_solar(ly, lm, ld, leap=False):
    return ("builtin_s", ly, lm, ld)


def solar_to_lunar(y, m, d):
    r = _call_iztro("s2l", y, m, d)
    if r:
        return (r["ly"], 1, 1, False)
    return _builtin_solar_to_lunar(y, m, d)
'''

LUNAR_TEST_IZTRO = '''
import lunar_calendar


def test_lunar_calls_backend():
    assert lunar_calendar.solar_to_lunar(2000, 1, 1)[0] == 2000
'''

DIRECT_BRIDGE_TEST = '''
import lunar_calendar


def test_direct_bridge_call():
    assert lunar_calendar._call_iztro("s2l", 2000, 1, 1) is None
'''

LUNAR_COLLECT_ONLY_TEST = '''
import sys

import lunar_calendar

if "--collect-only" in sys.argv:
    # violation fires ONLY during the collect-only session; the formal run
    # (no --collect-only in argv) stays legal
    lunar_calendar.solar_to_lunar(2000, 1, 1)


def test_ok():
    assert True
'''

EVIL_PLUGIN = '''
def pytest_sessionstart(session):
    pass
'''

DEFAULT_ENV = {
    "PATH": os.environ["PATH"],
    "SYSTEMROOT": os.environ.get("SYSTEMROOT", "C:\\Windows"),
    "TEMP": "{scratch_root}/{run_instance_id}/tmp",
    "TMP": "{scratch_root}/{run_instance_id}/tmp",
    "PYTHONIOENCODING": "utf-8",
    "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
    "XJ_GATE_INSTANCE": "{run_instance_id}",
}

PYTEST_ARGV = ["{python}", "-m", "pytest", "tests/", "-q",
               "-p", "no:cacheprovider", "-p", "pytest_timeout",
               "--timeout=60", "--junitxml", "{instance_dir}/junit.xml"]


def make_repo(tmp_path: Path, files: dict[str, str]) -> tuple[Path, str]:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "config", "core.autocrlf", "false")
    # pytest.ini pins pytest rootdir to the repo/snapshot root, keeping
    # nodeids in the short "tests/..." form (as in the real project repo).
    files = {"pytest.ini": "[pytest]\n", **files}
    for rel, content in files.items():
        p = repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8", newline="\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "init")
    head = _git(repo, "rev-parse", "HEAD").decode().strip()
    return repo, head


def make_profile(tmp_path: Path, repo: Path, *, kind="pytest", argv=None,
                 phase="candidate", extra_env=None, extra=None) -> Path:
    ev = tmp_path / "evidence"
    sc = tmp_path / "scratch"
    ev.mkdir(exist_ok=True)
    sc.mkdir(exist_ok=True)
    env = dict(DEFAULT_ENV)
    if extra_env:
        env.update(extra_env)
    profile = {
        "schema_version": "1.3",
        "profile_id": "protocol_test",
        "phase": phase,
        "kind": kind,
        "paths": {"evidence_root": str(ev), "scratch_root": str(sc),
                  "repo_root": str(repo)},
        "interpreter": {"path": sys.executable, "exe_sha256": _sha256(Path(sys.executable))},
        "argv_template": argv if argv is not None else list(PYTEST_ARGV),
        "env": {"construction": "empty_whitelist", "vars": env},
        "consumed_inputs": {"paths": ["tests/test_basic.py"]},
        "poll": {"interval_s": 0.15, "max_file_bytes": 50 * 1024 * 1024},
        "watchdog_seconds": 120,
        "backend_policy": {"default": "forbid_undeclared_fallback", "overrides": []},
    }
    if extra:
        profile.update(extra)
    path = tmp_path / "profile.json"
    path.write_text(json.dumps(profile, ensure_ascii=False), encoding="utf-8")
    return path


def run_gate(tmp_path, repo, head, profile_path, attest=False):
    return g.execute_gate(profile_path, head, attest)


def verdict_map(receipt):
    return {it["name"]: it for it in receipt["verdict"]["items"]}


def formal_bindings(tmp_path, head, nodeids):
    """Full formal-phase bindings fixture (member list, expected collection,
    toolchain pins, pytest pin, backend allow-list + self-report)."""
    ml = tmp_path / "members.json"
    ml.write_text(json.dumps(["tests/test_basic.py", "lunar_calendar.py"]),
                  encoding="utf-8")
    ec = tmp_path / "expected_collection.json"
    ec.write_text(json.dumps({"commit": head, "nodeids": nodeids}),
                  encoding="utf-8")
    import importlib.metadata as im
    gate_src = Path(g.__file__).resolve()
    plugin_src = Path(g._PLUGIN_SOURCE_PATH).resolve()
    bridge = (Path(sys.executable).parent.parent / "Lib" / "site-packages"
              / "iztro_py" / "utils" / "calendar.py")
    return {
        "consumed_inputs": {"member_list": {"path": str(ml), "sha256": _sha256(ml)}},
        "expected_collection": {"path": str(ec), "sha256": _sha256(ec),
                                "commit": head},
        "gate_source_sha256": _sha256(gate_src),
        "gate_plugin_source_sha256": _sha256(plugin_src),
        "interpreter": {"path": sys.executable,
                        "exe_sha256": _sha256(Path(sys.executable)),
                        "version": sys.version.split()[0]},
        "pytest_version": {"value": pytest.__version__},
        "backend_policy": {
            "default": "forbid_undeclared_fallback", "overrides": [],
            "allowed_interpreters": [{"path": sys.executable,
                                      "exe_sha256": _sha256(Path(sys.executable))}],
            "backend_self_report": {"package": "iztro_py",
                                    "version": im.version("iztro_py"),
                                    "bridge_module_sha256": _sha256(bridge)}},
    }


# ------------------------------------------------------------- positive runs

class TestCleanRuns:
    def test_clean_run_candidate_forces_non_authoritative(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        prof = make_profile(tmp_path, repo)
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 0, r
        rec = r["receipt"]
        assert rec["authoritative_merge_gate"] is False
        assert rec["evidence_level"] == "protocol_test"
        assert r["gate_valid"] is True
        assert rec["outcome"] == "completed" and rec["rc"] == 0
        vm = verdict_map(rec)
        for name in ("collection_equal", "junit_mapping", "runtime_consistent",
                     "plugin_evidence", "backend_policy", "head_equal",
                     "status_equal", "tracked_diff_equal", "refs_equal",
                     "snapshot_rescan", "poll_no_violation", "outcome_completed"):
            assert vm[name]["ok"] is True, (name, vm[name])
        assert rec["junit"]["testcases"] == 4

    def test_authoritative_failure_valid_evidence(self, tmp_path):
        repo, head = make_repo(tmp_path, {
            "tests/test_basic.py": FAIL_SUITE,
            "lunar_calendar.py": LUNAR_MODULE.format(iztro=sys.executable)})
        prof = make_profile(tmp_path, repo, phase="formal",
                            extra=formal_bindings(tmp_path, head, [
                                "tests/test_basic.py::test_alpha",
                                "tests/test_basic.py::test_beta_fails"]))
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 4, r
        rec = r["receipt"]
        assert r["gate_valid"] is True
        assert rec["authoritative_merge_gate"] is False
        # protocol_test profile_id can never publish authoritative evidence,
        # whatever the phase says
        assert rec["evidence_level"] == "protocol_test"

    def test_original_repo_modify_restore_is_valid(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        code = ("import sys,pathlib,time;"
                "p=pathlib.Path(sys.argv[1])/'tests/test_basic.py';"
                "b=p.read_bytes();p.write_bytes(b+b'#tmp\\n');time.sleep(0.3);"
                "p.write_bytes(b)")
        prof = make_profile(tmp_path, repo, kind="command",
                            argv=["{python}", "-c", code, str(repo)])
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 0, r
        assert r["gate_valid"] is True


# ------------------------------------------------------------- start refusals

class TestStartRefusals:
    def test_dirty_start_tracked(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        (repo / "tests/test_basic.py").write_text(PASS_SUITE + "\n# dirty\n",
                                                  encoding="utf-8")
        prof = make_profile(tmp_path, repo)
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 7
        assert r["error"]["code"] == "REFUSED:DIRTY_START"

    def test_dirty_start_untracked(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        (repo / "stray.txt").write_text("x", encoding="utf-8")
        prof = make_profile(tmp_path, repo)
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 7
        assert r["error"]["code"] == "REFUSED:DIRTY_START"

    def test_expect_head_not_head(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        _git(repo, "commit", "-q", "--allow-empty", "-m", "second")
        prof = make_profile(tmp_path, repo)
        r = run_gate(tmp_path, repo, head, prof)  # head is now stale
        assert r["exit_code"] == 7
        assert r["error"]["code"] == "REFUSED:BINDING"

    def test_expect_head_not_commit(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        blob = subprocess.run(
            ["git", "-C", str(repo), "hash-object", "-w", "--stdin"],
            input=b"x", capture_output=True).stdout.decode().strip()
        prof = make_profile(tmp_path, repo)
        r = run_gate(tmp_path, repo, blob, prof)
        assert r["exit_code"] == 7
        assert r["error"]["code"] == "REFUSED:BINDING"

    def test_evidence_root_inside_repo(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        prof = make_profile(tmp_path, repo,
                            extra={"paths": {"evidence_root": str(repo / "ev"),
                                             "scratch_root": str(tmp_path / "scratch"),
                                             "repo_root": str(repo)}})
        (tmp_path / "scratch").mkdir(exist_ok=True)
        (repo / "ev").mkdir()
        _git(repo, "add", "-A")
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 7
        assert r["error"]["code"] == "REFUSED:EVIDENCE_DIR"

    def test_concurrent_lock(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        rel = _git(repo, "rev-parse", "--git-common-dir").decode().strip()
        common = (repo / rel).resolve()
        lock = common / g.LOCK_NAME
        lock.write_text(json.dumps({"pid": os.getpid(), "start": time.time()}))
        try:
            prof = make_profile(tmp_path, repo)
            r = run_gate(tmp_path, repo, head, prof)
            assert r["exit_code"] == 7
            assert r["error"]["code"] == "REFUSED:RUN_IN_PROGRESS"
        finally:
            lock.unlink(missing_ok=True)

    def test_template_unknown_var(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        prof = make_profile(tmp_path, repo, argv=["{python}", "-c", "pass", "{bogus}"])
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 8
        assert "unknown template variable" in r["error"]["message"]


# --------------------------------------------------------------- drift cases

class TestDrift:
    def _cmd_profile(self, tmp_path, repo, code):
        return make_profile(tmp_path, repo, kind="command",
                            argv=["{python}", "-c", code, str(repo), "{scratch_root}"])

    def test_head_drift(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        code = ("import subprocess,sys;"
                "subprocess.run(['git','-C',sys.argv[1],'-c','user.name=t','-c','user.email=t@t',"
                "'commit','--allow-empty','-q','-m','x'],check=True)")
        prof = self._cmd_profile(tmp_path, repo, code)
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 6, r
        vm = verdict_map(r["receipt"])
        assert vm["head_equal"]["ok"] is False
        assert vm["refs_equal"]["ok"] is False

    def test_tracked_drift(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        code = "import sys;open(sys.argv[1]+'/tests/test_basic.py','a').write('#x')"
        prof = self._cmd_profile(tmp_path, repo, code)
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 6
        assert verdict_map(r["receipt"])["tracked_diff_equal"]["ok"] is False

    def test_status_drift_new_untracked(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        code = "import sys;open(sys.argv[1]+'/newfile.txt','w').write('x')"
        prof = self._cmd_profile(tmp_path, repo, code)
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 6
        assert verdict_map(r["receipt"])["status_equal"]["ok"] is False

    def test_input_fingerprint_drift_in_snapshot(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        code = ("import glob,sys;"
                "snap=glob.glob(sys.argv[2]+'/*/snap')[0];"
                "open(snap+'/tests/test_basic.py','a').write('#tamper')")
        prof = self._cmd_profile(tmp_path, repo, code)
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 6
        vm = verdict_map(r["receipt"])
        assert vm["snapshot_rescan"]["ok"] is False
        assert any(v["path"] == "tests/test_basic.py"
                   for v in vm["snapshot_rescan"]["detail"])

    def test_crlf_only_change_in_snapshot(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        code = ("import glob,sys,pathlib;"
                "snap=pathlib.Path(glob.glob(sys.argv[2]+'/*/snap')[0]);"
                "p=snap/'tests/test_basic.py';"
                "p.write_bytes(p.read_bytes().replace(b'\\n',b'\\r\\n'))")
        prof = self._cmd_profile(tmp_path, repo, code)
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 6
        assert verdict_map(r["receipt"])["snapshot_rescan"]["ok"] is False

    def test_poll_catches_modify_restore(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        code = ("import glob,sys,time,pathlib;"
                "snap=pathlib.Path(glob.glob(sys.argv[2]+'/*/snap')[0]);"
                "p=snap/'tests/test_basic.py';orig=p.read_bytes();"
                "p.write_bytes(orig+b'#poll\\n');time.sleep(1.0);p.write_bytes(orig)")
        prof = self._cmd_profile(tmp_path, repo, code)
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 6, r
        vm = verdict_map(r["receipt"])
        assert vm["poll_no_violation"]["ok"] is False
        assert vm["snapshot_rescan"]["ok"] is True  # restored: endpoint clean


# ------------------------------------------------------------- outcome cases

class TestOutcome:
    def test_timeout_kills_tree(self, tmp_path):
        """Watchdog timeout must kill the whole tree: the wrapped command spawns
        a grandchild sleeper; both must be dead after the gate times out."""
        pidfile = tmp_path / "pids.txt"
        code = (
            "import subprocess,sys,time,os;"
            "p=subprocess.Popen([sys.executable,'-c','import time;time.sleep(120)']);"
            f"open(r'{pidfile.as_posix()}','w').write(str(os.getpid())+' '+str(p.pid));"
            "time.sleep(120)")
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        prof = make_profile(tmp_path, repo, kind="command",
                            argv=["{python}", "-c", code],
                            extra={"watchdog_seconds": 3})
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 5, r
        rec = r["receipt"]
        assert rec["outcome"] == "timeout"
        assert rec["authoritative_merge_gate"] is False
        assert rec["cleanup_result"] == "done"
        parent_pid, child_pid = (int(x) for x in pidfile.read_text().split())
        assert not g._pid_alive(parent_pid)
        assert not g._pid_alive(child_pid)

    def test_incomplete_when_junit_missing(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        argv = [a for a in PYTEST_ARGV if a != "--junitxml" and not a.endswith("junit.xml")]
        prof = make_profile(tmp_path, repo, argv=argv)
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 5, r
        assert r["receipt"]["outcome"] == "incomplete"
        assert r["receipt"]["authoritative_merge_gate"] is False


# ----------------------------------------------------- junit projection (real)

class TestJunitProjection:
    def test_mixed_suite_projection_matches(self, tmp_path):
        """13 instances covering ALL ten supported sequences (incl. setup-skip /
        teardown-fail / double-fail / xfail / parametrized / setup-fail):
        projection must match real JUnit (14 testcases)."""
        repo, head = make_repo(tmp_path, {
            "tests/test_basic.py": MIXED_SUITE,
            "lunar_calendar.py": LUNAR_MODULE.format(iztro=sys.executable)})
        mixed_nodeids = [
            "tests/test_basic.py::test_pass", "tests/test_basic.py::test_fail",
            "tests/test_basic.py::test_skip", "tests/test_basic.py::test_xfail",
            "tests/test_basic.py::test_setup_skip", "tests/test_basic.py::test_teardown_fail",
            "tests/test_basic.py::test_double_fail", "tests/test_basic.py::test_call_skip_teardown_fail",
            "tests/test_basic.py::test_setup_skip_teardown_fail", "tests/test_basic.py::test_setup_fail",
            "tests/test_basic.py::test_setup_fail_teardown_fail",
            "tests/test_basic.py::test_param[one]", "tests/test_basic.py::test_param[two]"]
        prof = make_profile(tmp_path, repo, phase="formal",
                            extra=formal_bindings(tmp_path, head, mixed_nodeids))
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 4, r
        rec = r["receipt"]
        vm = verdict_map(rec)
        assert vm["junit_mapping"]["ok"] is True, vm["junit_mapping"]
        assert rec["junit"]["testcases"] == 14
        assert r["gate_valid"] is True

    def test_projection_functions_roundtrip(self):
        merged = {
            ("tests/test_x.py::test_double", 1): {
                "outcome": "failed", "wasxfail": False,
                "phases": {"setup": "passed", "call": "failed", "teardown": "failed"}},
            ("tests/test_x.py::test_sskip", 1): {
                "outcome": "skipped", "wasxfail": False,
                "phases": {"setup": "skipped", "teardown": "failed"}},
        }
        c = g.project_junit(merged)
        assert c[("tests.test_x", "test_double", (("failure", None),))] == 1
        assert c[("tests.test_x", "test_double", (("error", None),))] == 1
        assert c[("tests.test_x", "test_sskip",
                  (("skipped", "pytest.skip"), ("error", None)))] == 1

    def test_mapping_mismatch_detected(self):
        merged = {
            ("tests/test_x.py::test_a", 1): {
                "outcome": "passed", "wasxfail": False,
                "phases": {"setup": "passed", "call": "passed", "teardown": "passed"}},
        }
        projected = g.project_junit(merged)
        actual = dict(projected)
        actual[("tests.test_x", "test_a", (("error", None),))] = 1
        from collections import Counter
        assert Counter(actual) != projected

    def test_junit_addr(self):
        assert g.junit_addr("tests/test_x.py::TestA::test_b[p]") == (
            "tests.test_x.TestA", "test_b[p]")
        assert g.junit_addr("tests/sub/test_y.py::test_c") == (
            "tests.sub.test_y", "test_c")


# ------------------------------------------------------------ backend policy

class TestBackendPolicy:
    def _lunar_repo(self, tmp_path, iztro, test_file=LUNAR_TEST):
        return make_repo(tmp_path, {
            "tests/test_basic.py": PASS_SUITE,
            "tests/test_lunar.py": test_file,
            "lunar_calendar.py": LUNAR_MODULE.format(iztro=iztro),
        })

    def test_fallback_violation_probe_ok_bridge_fails(self, tmp_path):
        """Probe succeeds (real iztro_py importable in .venv), runtime bridge
        fails -> builtin hit -> FALLBACK_VIOLATION, gate invalid."""
        repo, head = self._lunar_repo(tmp_path, sys.executable)
        prof = make_profile(tmp_path, repo)
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 6, r
        vm = verdict_map(r["receipt"])
        assert vm["backend_policy"]["ok"] is False
        kinds = [v["kind"] for v in vm["backend_policy"]["detail"]]
        assert "FALLBACK_VIOLATION" in kinds

    def test_fallback_undetected_with_mutant_plugin(self, tmp_path, monkeypatch):
        """Mutation control with an ISOLATED mutant plugin (no runtime bypass
        switch): with the backend-wrap block removed, the same violation must
        go undetected — proving the wrap is the detection path."""
        repo, head = self._lunar_repo(tmp_path, sys.executable)
        mutant_src = (Path(__file__).resolve().parents[1]
                      / "scripts" / "gate_conftest_plugin.py").read_text(encoding="utf-8")
        needle = '        bridge_name, builtin_names = spec["wrap"]'
        assert needle in mutant_src
        mutant_src = mutant_src.replace(needle, '        bridge_name, builtin_names = "", ()')
        mutant = tmp_path / "mutant_plugin.py"
        mutant.write_text(mutant_src, encoding="utf-8")
        monkeypatch.setattr(g, "_PLUGIN_SOURCE_PATH", mutant)
        prof = make_profile(tmp_path, repo)
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 0, r
        assert verdict_map(r["receipt"])["backend_policy"]["ok"] is True

    def test_override_declared_builtin_passes(self, tmp_path):
        repo, head = self._lunar_repo(tmp_path, None)
        prof = make_profile(tmp_path, repo, extra={
            "backend_policy": {
                "default": "forbid_undeclared_fallback",
                "require_expected_hit_for_overrides": True,
                "overrides": [{"nodeid": "tests/test_lunar.py::test_lunar_calls_backend",
                               "expected_backend": "builtin"}],
            }})
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 0, r
        assert verdict_map(r["receipt"])["backend_policy"]["ok"] is True

    def test_undeclared_builtin_hit_rejected(self, tmp_path):
        """Builtin hit in a nodeid NOT in overrides -> violation even though an
        override exists for another test."""
        repo, head = self._lunar_repo(tmp_path, None)
        prof = make_profile(tmp_path, repo, extra={
            "backend_policy": {
                "default": "forbid_undeclared_fallback",
                "require_expected_hit_for_overrides": True,
                "overrides": [{"nodeid": "tests/test_basic.py::test_alpha",
                               "expected_backend": "builtin"}],
            }})
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 6
        kinds = [v["kind"] for v in verdict_map(r["receipt"])["backend_policy"]["detail"]]
        assert "FALLBACK_VIOLATION" in kinds

    def test_backend_not_exercised(self, tmp_path):
        repo, head = self._lunar_repo(tmp_path, None, test_file=LUNAR_TEST_NO_CALL)
        prof = make_profile(tmp_path, repo, extra={
            "backend_policy": {
                "default": "forbid_undeclared_fallback",
                "require_expected_hit_for_overrides": True,
                "overrides": [{"nodeid": "tests/test_lunar.py::test_lunar_no_call",
                               "expected_backend": "builtin"}],
            }})
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 6
        kinds = [v["kind"] for v in verdict_map(r["receipt"])["backend_policy"]["detail"]]
        assert "backend_not_exercised" in kinds


# ------------------------------------------------------- plugin / conftest

class TestPluginEvidence:
    def test_existing_root_conftest_refused(self, tmp_path):
        repo, head = make_repo(tmp_path, {
            "tests/test_basic.py": PASS_SUITE,
            "conftest.py": "# pre-existing root conftest\n",
        })
        prof = make_profile(tmp_path, repo)
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 7
        assert r["error"]["code"] == "REFUSED:SNAPSHOT_HAS_ROOT_CONFTEST"

    def test_no_injection_no_success(self, tmp_path):
        """With conftest injection disabled there must be no plugin evidence
        and no successful authoritative outcome."""
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        prof = make_profile(tmp_path, repo, extra={"inject_conftest": False})
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] in (5, 6), r
        rec = r["receipt"]
        assert rec["authoritative_merge_gate"] is False
        assert verdict_map(rec)["junit_mapping"]["ok"] is False

    def test_unexpected_third_party_plugin_rejected(self, tmp_path):
        repo, head = make_repo(tmp_path, {
            "tests/test_basic.py": PASS_SUITE,
            "evil_plugin.py": EVIL_PLUGIN,
        })
        argv = PYTEST_ARGV[:-2] + ["-p", "evil_plugin"] + PYTEST_ARGV[-2:]
        prof = make_profile(tmp_path, repo, argv=argv)
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 6, r
        assert verdict_map(r["receipt"])["plugin_evidence"]["ok"] is False

    def test_classify_plugins_categories(self):
        loaded = [
            {"name": "pytest_timeout", "module_path": "/x/site-packages/pytest_timeout.py", "version": "2.4.0"},
            {"name": "runner", "module_path": "/x/site-packages/_pytest/runner.py", "version": None},
            {"name": "14036", "module_path": "/repo/conftest.py", "version": None},
            {"name": "weird", "module_path": None, "version": None},
        ]
        classified, errors = g.classify_plugins(
            loaded, "/repo/conftest.py",
            ["/x/site-packages/pytest", "/x/site-packages/_pytest"])
        cats = {c["name"]: c["category"] for c in classified}
        assert cats["pytest_timeout"] == "third_party"
        assert cats["runner"] == "builtin"
        assert cats["14036"] == "conftest_injected"
        assert cats["weird"] == "unclassifiable"
        assert errors


# ------------------------------------------------------------ external inputs

class TestExternalInputs:
    def _db_repo(self, tmp_path):
        repo, head = make_repo(tmp_path, {
            "tests/test_basic.py": PASS_SUITE,
            ".gitignore": "data/\n",
        })
        (repo / "data").mkdir(exist_ok=True)
        (repo / "data/x.db").write_bytes(b"db-bytes")
        (repo / "data/x.db-shm").write_bytes(b"shm-bytes")
        (repo / "data/x.db-wal").write_bytes(b"")
        return repo, head

    def _db_entry(self, repo):
        def st(p):
            b = p.read_bytes()
            return {"present": True, "empty": len(b) == 0, "size": len(b),
                    "sha256": hashlib.sha256(b).hexdigest()}
        return [{
            "id": "x_db", "tracking": "untracked",
            "source_path": "data/x.db", "snapshot_path": "data/x.db",
            "expected": st(repo / "data/x.db"),
            "sidecars": [
                {"suffix": "-wal", "expected": st(repo / "data/x.db-wal")},
                {"suffix": "-shm", "expected": st(repo / "data/x.db-shm")},
            ],
            "integrity_rule": "any change = drift",
        }]

    def _ext_profile(self, tmp_path, repo, entry):
        return make_profile(
            tmp_path, repo, kind="command", argv=["{python}", "-c", "pass"],
            extra={"external_inputs": entry, "capture_interval_s": 0.2})

    def test_external_input_ok(self, tmp_path):
        repo, head = self._db_repo(tmp_path)
        prof = self._ext_profile(tmp_path, repo, self._db_entry(repo))
        r = run_gate(tmp_path, repo, head, prof, attest=True)
        assert r["exit_code"] == 0, r
        rec = r["receipt"]
        assert rec["attestations"]["premise_no_concurrent_writer"] is True

    def test_external_input_requires_attestation(self, tmp_path):
        repo, head = self._db_repo(tmp_path)
        prof = self._ext_profile(tmp_path, repo, self._db_entry(repo))
        r = run_gate(tmp_path, repo, head, prof, attest=False)
        assert r["exit_code"] == 7
        assert r["error"]["code"] == "REFUSED:ATTESTATION_REQUIRED"

    def test_external_input_identity_mismatch(self, tmp_path):
        repo, head = self._db_repo(tmp_path)
        entry = self._db_entry(repo)
        entry[0]["expected"]["sha256"] = "0" * 64
        prof = self._ext_profile(tmp_path, repo, entry)
        r = run_gate(tmp_path, repo, head, prof, attest=True)
        assert r["exit_code"] == 7
        assert r["error"]["code"] == "REFUSED:INPUT_IDENTITY_MISMATCH"

    def test_external_input_wal_nonempty_unstable(self, tmp_path):
        repo, head = self._db_repo(tmp_path)
        (repo / "data/x.db-wal").write_bytes(b"wal-bytes")
        entry = self._db_entry(repo)
        prof = self._ext_profile(tmp_path, repo, entry)
        r = run_gate(tmp_path, repo, head, prof, attest=True)
        assert r["exit_code"] == 7
        assert r["error"]["code"] == "REFUSED:INPUT_UNSTABLE"


# ---------------------------------------------------------------- unit cases

class TestUnits:
    def _mk(self, nodeid, whens_outcomes):
        return [{"nodeid": nodeid, "when": w, "outcome": o, "run_index": 1,
                 "wasxfail": False} for w, o in whens_outcomes]

    def test_sequence_missing_teardown(self):
        groups = g.group_instances(self._mk("t::a", [("setup", "passed"), ("call", "passed")]))
        with pytest.raises(g.GateError):
            g.validate_and_merge(groups)

    def test_sequence_call_without_setup_pass(self):
        groups = g.group_instances(self._mk(
            "t::a", [("setup", "failed"), ("call", "passed"), ("teardown", "passed")]))
        with pytest.raises(g.GateError):
            g.validate_and_merge(groups)

    def test_sequence_duplicate_phase(self):
        groups = g.group_instances(self._mk(
            "t::a", [("setup", "passed"), ("call", "passed"),
                     ("call", "passed"), ("teardown", "passed")]))
        with pytest.raises(g.GateError):
            g.validate_and_merge(groups)

    def test_setup_skipped_merge_is_skipped_not_passed(self):
        groups = g.group_instances(self._mk(
            "t::a", [("setup", "skipped"), ("teardown", "passed")]))
        merged = g.validate_and_merge(groups)
        assert merged[("t::a", 1)]["outcome"] == "skipped"

    def test_duplicate_nodeid_two_instances(self):
        reps = (self._mk("t::a", [("setup", "passed"), ("call", "passed"), ("teardown", "passed")])
                + [{**r, "run_index": 2} for r in
                   self._mk("t::a", [("setup", "passed"), ("call", "failed"), ("teardown", "passed")])])
        merged = g.validate_and_merge(g.group_instances(reps))
        assert len(merged) == 2
        outcomes = sorted(m["outcome"] for m in merged.values())
        assert outcomes == ["failed", "passed"]

    def test_substitute_guards(self):
        with pytest.raises(g.GateError):
            g.substitute("a {unknown} b", {"{python}": "x"})
        with pytest.raises(g.GateError):
            g.substitute("a } b", {"{python}": "x"})

    def test_parse_events_trailing_partial(self):
        raw = b'{"type":"runtime_record"}\n{"type":"session_'
        events, truncated = g.parse_events(raw)
        assert truncated is True and len(events) == 1


# ------------------------------------------------------------- binding checks

class TestBindings:
    def test_lock_resolves_to_test_repo(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        common = g._git_common_dir(repo)
        assert common == (repo / ".git").resolve()

    def test_data_source_commit_mismatch(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        prof = make_profile(tmp_path, repo,
                            extra={"data_source_commit": "0" * 40})
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 7
        assert r["error"]["code"] == "REFUSED:COMMIT_DATA_MISMATCH"

    def test_pytest_version_pin_ok(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        prof = make_profile(tmp_path, repo,
                            extra={"pytest_version": pytest.__version__})
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 0, r

    def test_pytest_version_mismatch(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        prof = make_profile(tmp_path, repo, extra={"pytest_version": "0.0.0"})
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 6
        assert verdict_map(r["receipt"])["pytest_version_pinned"]["ok"] is False

    def test_backend_allowlist_ok(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        prof = make_profile(tmp_path, repo, extra={"backend_policy": {
            "default": "forbid_undeclared_fallback", "overrides": [],
            "allowed_interpreters": [{"path": sys.executable,
                                      "exe_sha256": _sha256(Path(sys.executable))}]}})
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 0, r

    def test_backend_allowlist_rejects_offlist(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        prof = make_profile(tmp_path, repo, extra={"backend_policy": {
            "default": "forbid_undeclared_fallback", "overrides": [],
            "allowed_interpreters": [{"path": sys.executable,
                                      "exe_sha256": "0" * 64}]}})
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 6
        assert verdict_map(r["receipt"])["backend_allowlist"]["ok"] is False


# --------------------------------------------------- backend policy (cont.)

class TestBackendPolicyMore:
    def test_bridge_failed_standalone(self, tmp_path):
        """A lone failed bridge (no builtin fallback) must still be flagged."""
        repo, head = make_repo(tmp_path, {
            "tests/test_basic.py": PASS_SUITE,
            "tests/test_lunar.py": DIRECT_BRIDGE_TEST,
            "lunar_calendar.py": LUNAR_MODULE.format(iztro=sys.executable)})
        prof = make_profile(tmp_path, repo)
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 6
        kinds = [v["kind"] for v in verdict_map(r["receipt"])["backend_policy"]["detail"]]
        assert "BRIDGE_FAILED" in kinds

    def test_override_builtin_but_iztro_hit(self, tmp_path):
        """builtin-declared override hit by iztro instead: declared determinism
        broken, symmetric rejection."""
        repo, head = make_repo(tmp_path, {
            "tests/test_basic.py": PASS_SUITE,
            "tests/test_lunar.py": LUNAR_TEST_IZTRO,
            "lunar_calendar.py": LUNAR_MODULE_OK.format(iztro=sys.executable)})
        prof = make_profile(tmp_path, repo, extra={"backend_policy": {
            "default": "forbid_undeclared_fallback",
            "require_expected_hit_for_overrides": True,
            "overrides": [{"nodeid": "tests/test_lunar.py::test_lunar_calls_backend",
                           "expected_backend": "builtin"}]}})
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 6
        kinds = [v["kind"] for v in verdict_map(r["receipt"])["backend_policy"]["detail"]]
        assert "BACKEND_MISMATCH" in kinds


# ------------------------------------------------------------ wrap transparency

_FAKE_LUNAR_SRC = '''
def _call_iztro(op, *args, **kwargs):
    return {"op": op, "args": args, "kwargs": kwargs}


def _builtin_solar_to_lunar(year, month, day, **kwargs):
    if year < 0:
        raise ValueError("neg")
    # real lunar_calendar pattern: attribute cache accessed via the
    # MODULE-GLOBAL name, which after wrapping resolves to the wrapper
    if not hasattr(_builtin_solar_to_lunar, "_start_days"):
        _builtin_solar_to_lunar._start_days = [0]
    _builtin_solar_to_lunar._start_days[0] += 1
    return (year + month + day + kwargs.get("delta", 0),
            _builtin_solar_to_lunar._start_days[0])


def _builtin_lunar_to_solar(ly, lm, ld, leap=False):
    return (ly, lm, ld, leap)
'''


class TestWrapTransparency:
    def _fake_lunar(self):
        import types
        mod = types.ModuleType("lunar_calendar")
        mod._IZTRO_PYTHON = sys.executable
        exec(_FAKE_LUNAR_SRC, mod.__dict__)  # functions' globals == module dict
        return mod

    def test_wrap_preserves_behavior(self, tmp_path, monkeypatch):
        import gate_conftest_plugin as plug
        monkeypatch.setattr(plug, "EVENTS_PATH", str(tmp_path / "ev.jsonl"))
        fake = self._fake_lunar()
        # pre-wrap baseline: first/repeat call, kwargs, exception, cache
        pre1 = fake._builtin_solar_to_lunar(2000, 1, 1, delta=5)
        pre2 = fake._builtin_solar_to_lunar(2000, 1, 1, delta=5)
        assert pre1 == (2007, 1) and pre2 == (2007, 2)
        with pytest.raises(ValueError, match="neg"):
            fake._builtin_solar_to_lunar(-1, 1, 1)
        monkeypatch.setitem(sys.modules, "lunar_calendar", fake)
        plug._instrument_backends()
        wrapped_bridge = fake._call_iztro
        wrapped_builtin = fake._builtin_solar_to_lunar
        # kwargs pass-through (the reproduced TypeError before the fix)
        out = wrapped_bridge("s2l", 2000, 1, 1, extra=True)
        assert out["kwargs"] == {"extra": True} and out["args"] == (2000, 1, 1)
        # post-wrap results equal pre-wrap baseline; cache continues through
        # the module-global name (now resolving to the wrapper)
        post1 = wrapped_builtin(2000, 1, 1, delta=5)
        post2 = wrapped_builtin(2000, 1, 1, delta=5)
        assert post1 == (2007, 3) and post2 == (2007, 4)
        assert wrapped_builtin._start_days is fake.__dict__["_builtin_solar_to_lunar"]._start_days
        with pytest.raises(ValueError, match="neg"):
            wrapped_builtin(-1, 1, 1)


# -------------------------------------------------------------- artifact chain

class TestArtifactChain:
    def test_run_manifest_is_pre_execution_intent(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        prof = make_profile(tmp_path, repo)
        r = run_gate(tmp_path, repo, head, prof)
        inst = Path(r["instance_dir"])
        run_man = json.loads((inst / "run.manifest.json").read_bytes())
        assert "result" not in run_man and "rc" not in run_man
        assert run_man["argv"] and run_man["junit_expected"].endswith("junit.xml")
        post = json.loads((inst / "post.manifest.json").read_bytes())
        assert post["run_result"]["rc"] == 0
        assert post["events_sha256"] == hashlib.sha256(
            (inst / "events.jsonl").read_bytes()).hexdigest()
        rec = json.loads((inst / "receipt.json").read_bytes())
        assert rec["events"]["records"] > 0

    def test_run_manifest_written_before_run(self, tmp_path):
        """Timing mutation control: a test executing DURING the gate run asserts
        run.manifest.json already exists (pre-execution intent). If the write
        were moved after the run, this test would fail."""
        ev_dir = (tmp_path / "evidence").as_posix()
        timing_test = (
            "import os, json\nfrom pathlib import Path\n"
            "def test_run_manifest_mid_run():\n"
            f"    inst = Path(r'{ev_dir}') / 'protocol_test' / os.environ['XJ_GATE_INSTANCE']\n"
            "    m = json.loads((inst / 'run.manifest.json').read_bytes())\n"
            "    assert m['argv'] and 'rc' not in m\n"
        )
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE,
                                          "tests/test_timing.py": timing_test})
        prof = make_profile(tmp_path, repo)
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 0, r

    def test_verify_receipt_clean_then_tampered(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        prof = make_profile(tmp_path, repo)
        r = run_gate(tmp_path, repo, head, prof)
        inst = Path(r["instance_dir"])
        v = g.verify_receipt(inst)
        assert v["ok"] is True, v
        (inst / "junit.xml").write_bytes(b"<tampered/>")
        v2 = g.verify_receipt(inst)
        assert v2["ok"] is False
        assert any(c["artifact"] == "junit.xml" and not c["ok"]
                   for c in v2["checks"])

    def test_verify_receipt_binding_removal_still_rejects(self, tmp_path):
        """Tamper, then DELETE the receipt's junit binding: verification must
        still reject (missing binding with the file present is a failure,
        never a skip)."""
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        prof = make_profile(tmp_path, repo)
        r = run_gate(tmp_path, repo, head, prof)
        inst = Path(r["instance_dir"])
        (inst / "junit.xml").write_bytes(b"<tampered/>")
        receipt = json.loads((inst / "receipt.json").read_bytes())
        receipt["junit"] = None  # binding removed from receipt
        (inst / "receipt.json").write_bytes(json.dumps(receipt).encode())
        v = g.verify_receipt(inst)
        assert v["ok"] is False
        assert any(c["artifact"] == "junit.xml"
                   and c.get("reason") == "binding_absent_but_file_exists"
                   for c in v["checks"])

    def test_verify_receipt_cross_instance_swap(self, tmp_path):
        """A valid junit.xml from ANOTHER instance is still a replacement."""
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        prof = make_profile(tmp_path, repo)
        r1 = run_gate(tmp_path, repo, head, prof)
        r2 = run_gate(tmp_path, repo, head, prof)
        i1, i2 = Path(r1["instance_dir"]), Path(r2["instance_dir"])
        (i1 / "junit.xml").write_bytes((i2 / "junit.xml").read_bytes())
        v = g.verify_receipt(i1)
        assert v["ok"] is False
        assert any(c["artifact"] == "junit.xml" and not c["ok"] for c in v["checks"])

    def test_replacement_window_after_read_before_publish(self, tmp_path, monkeypatch):
        """Replace junit.xml AFTER the gate's verification read but BEFORE
        parse/count/publish: the receipt must bind the bytes actually read
        (not the replacement), and the post-hoc verifier must reject."""
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        prof = make_profile(tmp_path, repo)
        seen = {}
        orig_parse = g.parse_junit

        def swapped(raw):
            seen["raw_sha"] = hashlib.sha256(raw).hexdigest()
            inst = next((tmp_path / "evidence" / "protocol_test").iterdir())
            (inst / "junit.xml").write_bytes(b"<replaced/>")
            return orig_parse(raw)

        monkeypatch.setattr(g, "parse_junit", swapped)
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 0, r
        rec = r["receipt"]
        assert rec["junit"]["sha256"] == seen["raw_sha"]
        assert rec["authoritative_merge_gate"] is False
        v = g.verify_receipt(r["instance_dir"])
        assert v["ok"] is False
        assert any(c["artifact"] == "junit.xml" and not c["ok"] for c in v["checks"])


# ---------------------------------------------------------------- unit extras

class TestUnitsMore:
    def test_compute_flags(self):
        assert g.compute_flags("formal", "a2_non_e2e_full", True, "completed", 0) == \
            (True, "authoritative")
        assert g.compute_flags("formal", "a2_non_e2e_full", True, "completed", 1) == \
            (False, "authoritative_failure")
        assert g.compute_flags("formal", "a2_non_e2e_full", False, "completed", 1) == \
            (False, "invalid")
        assert g.compute_flags("formal", "protocol_test", True, "completed", 0) == \
            (False, "protocol_test")
        assert g.compute_flags("candidate", "a2_non_e2e_full", True, "completed", 0) == \
            (False, "protocol_test")
        assert g.compute_flags("protocol_test", "x", True, "completed", 0) == \
            (False, "protocol_test")

    def test_classify_rejects_spoofed_pytest_path(self):
        loaded = [{"name": "evil", "module_path": "C:/untrusted/_pytest/evil.py",
                   "version": None}]
        classified, errors = g.classify_plugins(
            loaded, "/snap/conftest.py",
            ["G:/project/agent/.venv/Lib/site-packages/pytest",
             "G:/project/agent/.venv/Lib/site-packages/_pytest"])
        assert classified[0]["category"] == "third_party"
        assert not errors


# ---------------------------------------------------- round-3 targeted cases

class TestBindingsMore:
    def test_allowlist_pairwise_wrong_path_right_sha(self, tmp_path):
        """Pairwise membership: real exe sha under a DIFFERENT path must not
        count (counterexample: path A + allowed interpreter B's sha)."""
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        prof = make_profile(tmp_path, repo, extra={"backend_policy": {
            "default": "forbid_undeclared_fallback", "overrides": [],
            "allowed_interpreters": [{"path": "C:/elsewhere/python.exe",
                                      "exe_sha256": _sha256(Path(sys.executable))}]}})
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 6
        assert verdict_map(r["receipt"])["backend_allowlist"]["ok"] is False

    def _real_iztro_expectation(self):
        import importlib.metadata as im
        ver = im.version("iztro_py")
        bridge = (Path(sys.executable).parent.parent / "Lib" / "site-packages"
                  / "iztro_py" / "utils" / "calendar.py")
        return {"package": "iztro_py", "version": ver,
                "bridge_module_sha256": _sha256(bridge)}

    def test_backend_self_report_pin_ok(self, tmp_path):
        repo, head = make_repo(tmp_path, {
            "tests/test_basic.py": PASS_SUITE,
            "tests/test_lunar.py": LUNAR_TEST_IZTRO,
            "lunar_calendar.py": LUNAR_MODULE_OK.format(iztro=sys.executable)})
        prof = make_profile(tmp_path, repo, extra={"backend_policy": {
            "default": "forbid_undeclared_fallback", "overrides": [],
            "backend_self_report": self._real_iztro_expectation()}})
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 0, r
        assert verdict_map(r["receipt"])["backend_self_report"]["ok"] is True

    def test_backend_self_report_pin_mismatch(self, tmp_path):
        repo, head = make_repo(tmp_path, {
            "tests/test_basic.py": PASS_SUITE,
            "tests/test_lunar.py": LUNAR_TEST_IZTRO,
            "lunar_calendar.py": LUNAR_MODULE_OK.format(iztro=sys.executable)})
        bad = self._real_iztro_expectation()
        bad["bridge_module_sha256"] = "0" * 64
        prof = make_profile(tmp_path, repo, extra={"backend_policy": {
            "default": "forbid_undeclared_fallback", "overrides": [],
            "backend_self_report": bad}})
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 6
        assert verdict_map(r["receipt"])["backend_self_report"]["ok"] is False

    def test_backend_self_report_pin_version_only_mismatch(self, tmp_path):
        """Only the version wrong (hash correct) must still fail — covers the
        field-mapping regression where version checking was silently skipped."""
        repo, head = make_repo(tmp_path, {
            "tests/test_basic.py": PASS_SUITE,
            "tests/test_lunar.py": LUNAR_TEST_IZTRO,
            "lunar_calendar.py": LUNAR_MODULE_OK.format(iztro=sys.executable)})
        bad = self._real_iztro_expectation()
        bad["version"] = "9.9.9"
        prof = make_profile(tmp_path, repo, extra={"backend_policy": {
            "default": "forbid_undeclared_fallback", "overrides": [],
            "backend_self_report": bad}})
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 6
        assert verdict_map(r["receipt"])["backend_self_report"]["ok"] is False

    def test_collection_time_backend_violation(self, tmp_path):
        """Violation occurs ONLY under --collect-only (import-time conditional);
        the formal run stays legal — so a run_session-only evaluation would
        falsely pass this fixture."""
        repo, head = make_repo(tmp_path, {
            "tests/test_basic.py": PASS_SUITE,
            "tests/test_lunar.py": LUNAR_COLLECT_ONLY_TEST,
            "lunar_calendar.py": LUNAR_MODULE.format(iztro=None)})
        prof = make_profile(tmp_path, repo)
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 6
        detail = verdict_map(r["receipt"])["backend_policy"]["detail"]
        assert any(v["kind"] == "FALLBACK_VIOLATION" and v["nodeid"] is None
                   for v in detail)


class TestUnitsRound3:
    def test_override_hit_borrow_across_instances_rejected(self):
        """Instance 2 of an override nodeid must not borrow instance 1's hit."""
        policy = {"require_expected_hit_for_overrides": True,
                  "overrides": [{"nodeid": "t::a", "expected_backend": "builtin"}]}
        events = [{"type": "backend_call", "nodeid": "t::a", "run_index": 1,
                   "backend_used": "builtin"}]
        merged = {("t::a", 1): {"outcome": "passed"},
                  ("t::a", 2): {"outcome": "passed"}}
        v = g.eval_backend_policy(events, merged, policy)
        assert [x["kind"] for x in v] == ["backend_not_exercised"]
        assert v[0]["run_index"] == 2

    def test_builtin_event_has_no_bridge_status(self, tmp_path, monkeypatch):
        """bridge_status is exactly the three-state set for bridge calls;
        builtin hits do not carry it (no out-of-vocabulary 'n/a')."""
        import gate_conftest_plugin as plug
        monkeypatch.setattr(plug, "EVENTS_PATH", str(tmp_path / "ev.jsonl"))
        fake = TestWrapTransparency()._fake_lunar()
        fake._IZTRO_PYTHON = None
        monkeypatch.setitem(sys.modules, "lunar_calendar", fake)
        plug._instrument_backends()
        fake._builtin_solar_to_lunar(2000, 1, 1)
        fake._call_iztro("s2l", 2000, 1, 1)
        records = [json.loads(l) for l in
                   (tmp_path / "ev.jsonl").read_text(encoding="utf-8").splitlines()]
        builtin = [r for r in records if r.get("backend_used") == "builtin"]
        bridge = [r for r in records if r.get("bridge_status")]
        assert builtin and all("bridge_status" not in r for r in builtin)
        assert {r["bridge_status"] for r in bridge} <= {"not_attempted", "succeeded", "failed"}


# --------------------------------------------- round-5 wiring gaps (closures)

class TestToolchainPins:
    def test_gate_source_sha_mismatch_refused(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        prof = make_profile(tmp_path, repo,
                            extra={"gate_source_sha256": "0" * 64})
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 7
        assert r["error"]["code"] == "REFUSED:TOOLCHAIN_MISMATCH"

    def test_plugin_source_sha_mismatch_refused(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        prof = make_profile(tmp_path, repo,
                            extra={"gate_plugin_source_sha256": "0" * 64})
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 7
        assert r["error"]["code"] == "REFUSED:TOOLCHAIN_MISMATCH"

    def test_toolchain_pins_ok(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        gate_src = Path(g.__file__).resolve()
        plugin_src = Path(g._PLUGIN_SOURCE_PATH).resolve()
        prof = make_profile(tmp_path, repo, extra={
            "gate_source_sha256": _sha256(gate_src),
            "gate_plugin_source_sha256": _sha256(plugin_src)})
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 0, r
        assert r["receipt"]["authoritative_merge_gate"] is False


class TestMemberListWiring:
    def _member_list(self, tmp_path, members):
        p = tmp_path / "members.json"
        p.write_text(json.dumps(members), encoding="utf-8")
        return {"path": str(p), "sha256": _sha256(p)}

    def test_member_list_sha_mismatch_refused(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        ml = self._member_list(tmp_path, ["tests/test_basic.py"])
        ml["sha256"] = "0" * 64
        prof = make_profile(tmp_path, repo,
                            extra={"consumed_inputs": {"member_list": ml}})
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 7
        assert r["error"]["code"] == "REFUSED:BINDING"
        assert "member list sha256" in r["error"]["message"]

    def test_member_list_consumed_and_bound(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        ml = self._member_list(tmp_path, ["tests/test_basic.py"])
        prof = make_profile(tmp_path, repo,
                            extra={"consumed_inputs": {"member_list": ml}})
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 0, r
        start = json.loads((Path(r["instance_dir"]) / "start.manifest.json").read_bytes())
        assert start["bindings"]["member_list"]["sha256"] == ml["sha256"]
        assert start["bindings"]["member_list"]["members"] == 1

    def test_formal_requires_member_list(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        prof = make_profile(tmp_path, repo, phase="formal")
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 7
        assert r["error"]["code"] == "REFUSED:BINDING"
        assert "consumed_inputs.member_list" in r["error"]["detail"]["missing"]

    def test_formal_placeholder_path_refused(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        prof = make_profile(tmp_path, repo, phase="formal",
                            extra={"paths": {"evidence_root": "<待裁定>",
                                             "scratch_root": str(tmp_path / "scratch"),
                                             "repo_root": str(repo)}})
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 7
        assert r["error"]["code"] in ("REFUSED:BINDING", "REFUSED:EVIDENCE_DIR")


class TestExpectedCollection:
    NODEIDS = ["tests/test_basic.py::test_alpha", "tests/test_basic.py::test_beta",
               "tests/test_basic.py::test_param[one]", "tests/test_basic.py::test_param[two]"]

    def _artifact(self, tmp_path, commit, nodeids):
        p = tmp_path / "expected_collection.json"
        p.write_text(json.dumps({"commit": commit, "nodeids": nodeids}),
                     encoding="utf-8")
        return {"path": str(p), "sha256": _sha256(p), "commit": commit}

    def test_expected_collection_match_ok(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        prof = make_profile(tmp_path, repo,
                            extra={"expected_collection": self._artifact(
                                tmp_path, head, self.NODEIDS)})
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 0, r
        vm = verdict_map(r["receipt"])
        assert vm["expected_collection_match"]["ok"] is True
        start = json.loads((Path(r["instance_dir"]) / "start.manifest.json").read_bytes())
        assert start["bindings"]["expected_collection"]["commit"] == head

    def test_collection_commit_mismatch_refused(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        art = self._artifact(tmp_path, "0" * 40, self.NODEIDS)
        prof = make_profile(tmp_path, repo, extra={"expected_collection": art})
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 7
        assert r["error"]["code"] == "REFUSED:BINDING"

    def test_collection_sha_mismatch_refused(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        art = self._artifact(tmp_path, head, self.NODEIDS)
        art["sha256"] = "0" * 64
        prof = make_profile(tmp_path, repo, extra={"expected_collection": art})
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 7
        assert r["error"]["code"] == "REFUSED:BINDING"

    def test_collection_multiset_mismatch_invalid(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        art = self._artifact(tmp_path, head, self.NODEIDS[:-1])  # one dropped
        prof = make_profile(tmp_path, repo, extra={"expected_collection": art})
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 6
        assert verdict_map(r["receipt"])["expected_collection_match"]["ok"] is False

    def test_collection_multiplicity_preserved(self, tmp_path):
        """Duplicate nodeid in the artifact must NOT silently match a single
        collection entry (multiset, not set)."""
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        art = self._artifact(tmp_path, head, self.NODEIDS + [self.NODEIDS[0]])
        prof = make_profile(tmp_path, repo, extra={"expected_collection": art})
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 6
        assert verdict_map(r["receipt"])["expected_collection_match"]["ok"] is False


class TestHooksSuppression:
    def test_hooks_override_suppresses_post_checkout(self, tmp_path):
        """Instance-owned empty hooks dir suppresses the post-checkout hook on
        snapshot creation; control without the override shows the hook engages
        (marker written, or on this host the hook's msys runtime crashes)."""
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        hooks = repo / ".git" / "hooks"
        hook = hooks / "post-checkout"
        hook.write_text("#!/bin/sh\ntouch HOOK_MARKER.txt\n", encoding="utf-8")
        snap = tmp_path / "scratch" / "snap"
        (tmp_path / "scratch").mkdir()
        nohooks = tmp_path / "nohooks"
        g.create_snapshot(repo, snap, head, nohooks)
        assert (snap / "tests/test_basic.py").exists()
        assert not (snap / "HOOK_MARKER.txt").exists()
        assert nohooks.is_dir() and not any(nohooks.iterdir())
        # control: raw git without the override engages the hook
        snap2 = tmp_path / "scratch" / "snap2"
        r = subprocess.run(["git", "-C", str(repo), "worktree", "add", "--detach",
                            str(snap2), head], capture_output=True)
        hook_engaged = r.returncode != 0 or (snap2 / "HOOK_MARKER.txt").exists()
        assert hook_engaged
        subprocess.run(["git", "-C", str(repo), "worktree", "remove", "--force",
                        str(snap2)], capture_output=True)
        subprocess.run(["git", "-C", str(repo), "worktree", "remove", "--force",
                        str(snap)], capture_output=True)

    def test_nohooks_dir_recorded(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        prof = make_profile(tmp_path, repo)
        r = run_gate(tmp_path, repo, head, prof)
        snap_man = json.loads(
            (Path(r["instance_dir"]) / "snapshot.manifest.json").read_bytes())
        nohooks = Path(snap_man["nohooks_dir"])
        assert nohooks.parent == Path(r["instance_dir"])  # instance-owned


# --------------------------------------- round-6 formal enforcement negatives

class TestFormalBindingEnforcement:
    def _full(self, tmp_path):
        repo, head = make_repo(tmp_path, {
            "tests/test_basic.py": PASS_SUITE,
            "lunar_calendar.py": LUNAR_MODULE.format(iztro=sys.executable)})
        nodeids = ["tests/test_basic.py::test_alpha", "tests/test_basic.py::test_beta",
                   "tests/test_basic.py::test_param[one]", "tests/test_basic.py::test_param[two]"]
        return repo, head, formal_bindings(tmp_path, head, nodeids)

    def test_formal_missing_toolchain_pin_refused(self, tmp_path):
        repo, head, extra = self._full(tmp_path)
        del extra["gate_source_sha256"]
        prof = make_profile(tmp_path, repo, phase="formal", extra=extra)
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 7
        assert "gate_source_sha256" in r["error"]["detail"]["missing"]

    def test_formal_missing_pytest_pin_refused(self, tmp_path):
        repo, head, extra = self._full(tmp_path)
        del extra["pytest_version"]
        prof = make_profile(tmp_path, repo, phase="formal", extra=extra)
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 7
        assert "pytest_version" in r["error"]["detail"]["missing"]

    def test_formal_missing_backend_allowlist_refused(self, tmp_path):
        repo, head, extra = self._full(tmp_path)
        del extra["backend_policy"]["allowed_interpreters"]
        prof = make_profile(tmp_path, repo, phase="formal", extra=extra)
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 7
        assert "backend_policy.allowed_interpreters" in r["error"]["detail"]["missing"]

    def test_formal_nested_pending_interpreter_rejected(self, tmp_path):
        repo, head, extra = self._full(tmp_path)
        prof = make_profile(tmp_path, repo, phase="formal", extra=extra)
        import json as _json
        doc = _json.loads(prof.read_text(encoding="utf-8"))
        doc["interpreter"]["status"] = "pending_E1"
        prof.write_text(_json.dumps(doc), encoding="utf-8")
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 7
        assert any("interpreter.status" in m for m in r["error"]["detail"]["missing"])

    def test_formal_nested_pending_overrides_rejected(self, tmp_path):
        repo, head, extra = self._full(tmp_path)
        prof = make_profile(tmp_path, repo, phase="formal", extra=extra)
        import json as _json
        doc = _json.loads(prof.read_text(encoding="utf-8"))
        doc["backend_policy"]["overrides_status"] = "pending_E2"
        prof.write_text(_json.dumps(doc), encoding="utf-8")
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 7
        assert any("overrides_status" in m for m in r["error"]["detail"]["missing"])

    def test_formal_fully_bound_green_but_nonauthoritative(self, tmp_path):
        """Fully bound formal profile runs clean; protocol_test profile_id keeps
        the receipt non-authoritative."""
        repo, head, extra = self._full(tmp_path)
        prof = make_profile(tmp_path, repo, phase="formal", extra=extra)
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 0, r
        assert r["receipt"]["authoritative_merge_gate"] is False
        assert r["receipt"]["evidence_level"] == "protocol_test"

    def test_formal_interpreter_version_mismatch_invalid(self, tmp_path):
        """Only interpreter.version wrong (9.9.9), all else intact: the runtime
        records must fail the pin — gate invalid, exit 6."""
        repo, head, extra = self._full(tmp_path)
        extra["interpreter"]["version"] = "9.9.9"
        prof = make_profile(tmp_path, repo, phase="formal", extra=extra)
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 6
        assert verdict_map(r["receipt"])["interpreter_version_pinned"]["ok"] is False


class TestMemberPathValidation:
    def _ml(self, tmp_path, members):
        p = tmp_path / "members.json"
        p.write_text(json.dumps(members), encoding="utf-8")
        return {"path": str(p), "sha256": _sha256(p)}

    def test_member_path_absolute_refused(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        prof = make_profile(tmp_path, repo, extra={"consumed_inputs": {
            "member_list": self._ml(tmp_path, ["C:/abs/x.py"])}})
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 7
        assert "absolute or escaping" in r["error"]["message"]

    def test_member_path_dotdot_refused(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        prof = make_profile(tmp_path, repo, extra={"consumed_inputs": {
            "member_list": self._ml(tmp_path, ["../escape.py"])}})
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 7

    def test_member_missing_from_tree_refused(self, tmp_path):
        repo, head = make_repo(tmp_path, {"tests/test_basic.py": PASS_SUITE})
        prof = make_profile(tmp_path, repo, extra={"consumed_inputs": {
            "member_list": self._ml(tmp_path, ["tests/test_basic.py",
                                               "tests/nonexistent.py"])}})
        r = run_gate(tmp_path, repo, head, prof)
        assert r["exit_code"] == 7
        assert "not present in tested commit tree" in r["error"]["message"]
