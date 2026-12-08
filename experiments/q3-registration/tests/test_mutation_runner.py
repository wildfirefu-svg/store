from __future__ import annotations

import json
import subprocess
from types import SimpleNamespace

import pytest

import check_mutations as runner


def evidence(failed=0, passed=0, errors=0):
    return dict(collected=failed + passed, failed=failed, passed=passed, skipped=0, errors=errors)


@pytest.mark.parametrize("status,exit_code,stdout,expected", [
    ("completed", 1, "1 failed, 2 passed in 0.20s\n", True),
    ("completed", 1, "2 failed in 0.20s\n", True),
    ("completed", 0, "3 passed in 0.20s\n", False),
    ("timeout", None, "1 failed in 0.20s\n", False),
    ("completed", 2, "1 failed in 0.20s\n", False),
    ("completed", 1, "RuntimeError: probe failed\n", False),
    ("completed", 1, "1 failed, 1 error in 0.20s\n", False),
    ("completed", 1, "ERROR collecting tests/test_x.py\n1 failed in 0.20s\n", False),
])
def test_kill_requires_completed_assertion_failure(status, exit_code, stdout, expected):
    result = dict(status=status, exit=exit_code, stdout=stdout, stderr="")
    result["evidence"] = evidence(failed=1) if expected else None
    assert runner.is_killed(result) is expected


@pytest.mark.parametrize("proof", [None, evidence(passed=1), evidence(failed=1, errors=1),
    {**evidence(failed=1), "failed": True}, {**evidence(failed=1), "extra": 1},
    {**evidence(failed=1), "collected": 0}])
def test_printed_failure_cannot_replace_pytest_evidence(proof):
    result = dict(status="completed", exit=1, stdout="1 failed in 0.01s\n",
                  stderr="", evidence=proof)
    assert runner.is_killed(result) is False


def test_phase_collector_does_not_treat_setup_or_collection_errors_as_kills():
    collector = runner.SuiteEvidence()
    collector.pytest_collection_finish(SimpleNamespace(items=[1, 2]))
    collector.pytest_collectreport(SimpleNamespace(failed=True))
    collector.pytest_runtest_logreport(SimpleNamespace(when="setup", failed=True, skipped=False))
    collector.pytest_runtest_logreport(SimpleNamespace(when="call", failed=True, skipped=False, passed=False))
    collector.pytest_runtest_logreport(SimpleNamespace(when="teardown", failed=True, skipped=False))
    assert collector.result == dict(collected=2, failed=1, passed=0, skipped=0, errors=3)


@pytest.mark.parametrize("message", ["E TimeoutError", "E threading.BrokenBarrierError", "snapshot release missing",
    "first request did not reach oracle", "writer did not attempt real lock"])
def test_internal_wait_failure_is_not_a_kill(message):
    collector = runner.SuiteEvidence()
    collector.pytest_collection_finish(SimpleNamespace(items=[1]))
    collector.pytest_runtest_logreport(SimpleNamespace(when="call", failed=True,
        passed=False, skipped=False, longrepr=SimpleNamespace(
            reprcrash=SimpleNamespace(message=message))))
    result = dict(status="completed", exit=1, stdout="1 failed in 0.01s\n",
                  stderr="", evidence=collector.result)
    assert collector.result["errors"] == 1 and collector.result["failed"] == 0
    assert runner.is_killed(result) is False


def test_original_mutations_keep_definitions_and_use_existing_owner_suite():
    cases = runner.mutation_cases()
    assert [case[:4] for case in cases[:14]] == runner.CASES
    assert {case[4] for case in cases[:14]} == {
        "tests/test_sources.py", "tests/test_protocol.py", "tests/test_state.py"}
    root = runner.Path(runner.__file__).resolve().parent
    for _, module, _, _, target in cases[:14]:
        assert target == f"tests/test_{module.removeprefix('q3_registry_')}.py"
        assert (root / target).is_file()


def test_child_timeout_retains_diagnostics_and_original_budget(monkeypatch):
    calls = []

    def timeout(command, **kwargs):
        calls.append((command, kwargs))
        raise subprocess.TimeoutExpired(command, kwargs["timeout"],
                                        output=b"partial\n", stderr=b"stack\n")

    monkeypatch.setattr(runner.subprocess, "run", timeout)
    result = runner.run_child(["synthetic-python"], ".", {})
    assert result["status"] == "timeout" and result["exit"] is None
    assert result["stdout"] == "partial\n" and result["stderr"] == "stack\n"
    assert result["seconds"] >= 0
    assert len(calls) == 1 and calls[0][1]["timeout"] == 60
    assert not runner.is_killed(result)


def test_baseline_timeout_delivers_incomplete_json_without_mutants(monkeypatch, capsys):
    calls = []

    def timeout(command, **kwargs):
        calls.append(command)
        raise subprocess.TimeoutExpired(command, kwargs["timeout"], output=b"partial\n")

    monkeypatch.setattr(runner.subprocess, "run", timeout)
    assert runner.main() == 1
    report = json.JSONDecoder().raw_decode(capsys.readouterr().out.split("REPORT\n", 1)[1])[0]
    assert report["baseline_passed"] is False and report["complete"] is False
    assert report["baseline"]["status"] == "timeout"
    assert report["results"] == [] and report["expected_mutations"] == 139
    assert len(calls) == 1


def test_mutant_timeout_is_not_a_kill_or_a_complete_run(monkeypatch, capsys):
    calls = []

    def results(command, **kwargs):
        calls.append(command)
        if len(calls) == 1:
            return subprocess.CompletedProcess(command, 0,
                "PYTEST_RESULT " + json.dumps(evidence(passed=1)) + "\n", "")
        raise subprocess.TimeoutExpired(command, kwargs["timeout"],
                                        output=b"1 failed in 0.01s\n")

    monkeypatch.setattr(runner.subprocess, "run", results)
    assert runner.main() == 1
    report = json.JSONDecoder().raw_decode(capsys.readouterr().out.split("REPORT\n", 1)[1])[0]
    assert report["baseline_passed"] is True and report["complete"] is False
    assert report["results"][0]["status"] == "timeout"
    assert report["results"][0]["killed"] is False
    assert report["results"][0]["exit"] is None
    assert report["expected_mutations"] == 139 and len(report["results"]) == 1
    assert len(calls) == 2  # No retry or attempt to stitch partial runs.


@pytest.mark.parametrize("mutant_stdout,exit_code", [
    ("1 failed in 0.01s\n", 0),
    ("1 passed in 0.01s\n", 1),
    ("ERROR collecting synthetic.py\n1 error in 0.01s\n", 1),
])
def test_complete_report_distinguishes_kills_survivors_and_errors(
        monkeypatch, capsys, mutant_stdout, exit_code):
    count = 0

    def results(command, **kwargs):
        nonlocal count
        count += 1
        stdout = "1 passed in 0.01s\n" if count == 1 else mutant_stdout
        code = 0 if count == 1 else (2 if "ERROR collecting" in stdout else
                                  1 if "failed" in stdout else 0)
        proof = evidence(passed=1) if code == 0 else evidence(failed=1, errors=int(code == 2))
        stdout += "PYTEST_RESULT " + json.dumps(proof) + "\n"
        return subprocess.CompletedProcess(command, code, stdout, "")

    monkeypatch.setattr(runner.subprocess, "run", results)
    assert runner.main() == exit_code
    report = json.JSONDecoder().raw_decode(capsys.readouterr().out.split("REPORT\n", 1)[1])[0]
    assert report["baseline_passed"] is True and report["complete"] is True
    assert len(report["results"]) == report["expected_mutations"] == 139
    assert len({item["mutation"] for item in report["results"]}) == 139
    assert all(item["killed"] is (exit_code == 0) for item in report["results"])
    assert count == 140


def test_real_child_pytest_call_failure_has_phase_evidence():
    name, module, old, new = runner.CASES[1]
    assert name == "duplicate-key"
    root = runner.Path(runner.__file__).resolve().parent
    source = (root / f"{module}.py").read_text(encoding="utf-8")
    assert source.count(old) == 1
    args = runner.fresh_args("tests/test_protocol.py::test_json_rejects_bad_bytes")
    worker = (f"import {module} as m; "
              f"exec(compile({source.replace(old, new)!r}, m.__file__, 'exec'), m.__dict__); "
              + runner.pytest_worker(args))
    env = {**runner.os.environ, "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
           "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"}
    result = runner.run_child([runner.sys.executable, "-B", "-c", worker], root, env)
    assert result["status"] == "completed" and result["exit"] == 1
    assert result["evidence"] == evidence(failed=2, passed=9)
    assert runner.is_killed(result)


@pytest.mark.parametrize("fault", ["future", "barrier"])
def test_real_child_timeout_exception_is_not_a_kill(fault):
    root = runner.Path(runner.__file__).resolve().parent
    args = runner.fresh_args("tests/test_protocol.py::test_canonical_preserves_values")
    expression = ("(_ for _ in ()).throw(TimeoutError('synthetic wait'))" if fault == "future"
                  else "__import__('threading').Barrier(2).wait(timeout=0)")
    worker = ("import q3_registry_protocol as m; "
              f"m.canonical = lambda value: {expression}; "
              + runner.pytest_worker(args))
    env = {**runner.os.environ, "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
           "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"}
    result = runner.run_child([runner.sys.executable, "-B", "-c", worker], root, env)
    assert result["status"] == "completed" and result["exit"] == 1
    assert result["evidence"] == dict(collected=1, failed=0, passed=0, skipped=0, errors=1)
    assert runner.is_killed(result) is False
