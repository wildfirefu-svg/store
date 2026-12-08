from __future__ import annotations

from pathlib import Path
import subprocess
import sys

import pytest

import q3_registry_cli as cli
from q3_registry_protocol import ProtocolError, canonical, decode_json
from test_errors import EXPECTED
from test_responses import query
from test_state import Harness


ROOT = Path(__file__).resolve().parents[1]


def captured(mode):
    h = Harness()
    if mode == "query":
        raw = query()
        return raw, h.registry.query(raw)
    raw = canonical(h.prepare("REGISTER", "x"))
    return raw, h.registry.apply(raw)


def run(mode, request, response, *extra):
    return subprocess.run([sys.executable, "-B", str(ROOT / "q3_registry_cli.py"),
        "--mode", mode, "--repo-id", "synthetic:q3", "--request-hex", request.hex(), *extra],
        input=response, capture_output=True, timeout=10)


@pytest.mark.parametrize("mode", ["query", "mutation"])
def test_real_subprocess_success_preserves_diagnostic_bytes(mode):
    request, response = captured(mode)
    raw = canonical(response)
    result = run(mode, request, raw)
    assert result.returncode == 0
    assert result.stdout == raw
    assert result.stderr == b""
    current = response if mode == "query" else response["current"]
    assert current["allowed_operations"] == []
    assert current["diagnostic_only"] is True


@pytest.mark.parametrize("mode", ["query", "mutation"])
@pytest.mark.parametrize("code,exit_code", EXPECTED.items())
def test_real_subprocess_every_error_code_matches_spec(mode, code, exit_code):
    request, _ = captured(mode)
    value = dict(schema_version="1.0", request_id=decode_json(request)["request_id"],
                 code=code, diagnostic_only=True)
    result = run(mode, request, canonical(value))
    assert result.returncode == exit_code
    assert result.stdout == canonical(value)
    assert result.stderr == b""


@pytest.mark.parametrize("code,exit_code", EXPECTED.items())
def test_evaluator_consumes_remote_error_without_success_fallback(code, exit_code):
    request, _ = captured("query")
    value = dict(schema_version="1.0", request_id=decode_json(request)["request_id"],
                 code=code, diagnostic_only=True)
    assert cli.evaluate(canonical(value), request, "synthetic:q3", "query") == (value, exit_code)


def test_real_subprocess_old_success_reports_current_revocation():
    h = Harness()
    request = canonical(h.prepare("REGISTER", "x"))
    first = h.registry.apply(request)
    h.send("REVOKE", "x")
    retry = h.registry.apply(request)
    result = run("mutation", request, canonical(retry))
    assert result.returncode == 0
    value = decode_json(result.stdout)
    assert value["event_sha256"] == first["event_sha256"]
    assert value["event_revision"] == 1
    assert value["current"]["revision"] == 2
    assert value["current"]["local_state"] == "revoked"
    assert value["current"]["allowed_operations"] == []


@pytest.mark.parametrize("args", [[], ["--mode", "deploy"],
    ["--mode", "query", "--repo-id", "synthetic:q3", "--request-hex", "invalid"],
    ["--mode", "query", "--repo-id", "synthetic:q3", "--request-hex", "00", "--publish"]])
def test_bad_cli_arguments_exit_two(args):
    result = subprocess.run([sys.executable, "-B", str(ROOT / "q3_registry_cli.py"), *args],
        input=b"", capture_output=True, timeout=10)
    assert result.returncode == 2
    assert result.stdout == b""
    assert result.stderr


@pytest.mark.parametrize("bad", [b"\xff", b"{}", b"{\"code\":\"UNKNOWN\"}",
    canonical(dict(schema_version="1.0", request_id="wrong", code="RECOVERY_REQUIRED",
                   diagnostic_only=True))])
def test_invalid_response_generates_local_rejection_not_fake_success(bad):
    request, _ = captured("query")
    result = run("query", request, bad)
    assert result.returncode == 1
    value = decode_json(result.stdout)
    assert set(value) == {"schema_version", "request_id", "code", "diagnostic_only"}
    assert value["request_id"] == decode_json(request)["request_id"]
    assert value["code"] in ("FORMAT_INVALID", "IDENTITY_MISMATCH")
    assert value["diagnostic_only"] is True


def test_unparsed_request_local_error_has_null_id():
    result = run("query", b"\xff", b"{}")
    assert result.returncode == 1
    assert decode_json(result.stdout) == dict(schema_version="1.0", request_id=None,
        code="FORMAT_INVALID", diagnostic_only=True)


@pytest.mark.parametrize("field,value", [("schema_version", "1.2"),
    ("repo_id", "synthetic:other"), ("minimum_revision", True), ("extra", "unknown")])
def test_parsed_request_id_is_preserved_when_other_fields_fail(field, value):
    request, _ = captured("query")
    data = decode_json(request)
    data[field] = value
    local, exit_code = cli.evaluate(b"{}", canonical(data), "synthetic:q3", "query")
    assert exit_code == 1
    assert local["request_id"] == data["request_id"]
    result = run("query", canonical(data), b"{}")
    assert result.returncode == 1
    assert decode_json(result.stdout)["request_id"] == data["request_id"]


def test_unknown_runtime_or_protocol_error_fails_closed(monkeypatch):
    request, _ = captured("query")
    for error in (RuntimeError("private diagnostic"), ProtocolError("UNKNOWN", "private")):
        def fail(*args, **kwargs):
            raise error
        monkeypatch.setattr(cli, "consume_response", fail)
        value, exit_code = cli.evaluate(b"{}", request, "synthetic:q3", "query")
        assert exit_code == 3
        assert value == dict(schema_version="1.0", request_id=decode_json(request)["request_id"],
            code="AUTHORITY_UNAVAILABLE", diagnostic_only=True)


def test_non_synthetic_repo_and_mode_are_rejected():
    request, response = captured("query")
    for repo, mode in (("real:q3", "query"), ("synthetic:q3", "publish")):
        value, exit_code = cli.evaluate(canonical(response), request, repo, mode)
        assert exit_code == 1
        assert value["code"] == "FORMAT_INVALID"
