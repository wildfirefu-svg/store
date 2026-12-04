from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "verify_release_candidate.py"


def _load():
    spec = importlib.util.spec_from_file_location("verify_release_candidate", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MOD = _load()


def test_run_step_captures_success():
    out = MOD.run_step("ok", ["-c", "print('hello')"])
    assert out["exit"] == 0
    assert out["tail"] == ["hello"]
    assert out["name"] == "ok"


def test_run_step_captures_failure():
    out = MOD.run_step("bad", ["-c", "raise SystemExit(3)"])
    assert out["exit"] == 3


def test_payload_identity_counts_files(tmp_path):
    payload = tmp_path / "XuanJiZi"
    (payload / "_internal").mkdir(parents=True)
    (payload / "XuanJiZi.exe").write_bytes(b"exe-bytes")
    (payload / "_internal" / "a.txt").write_text("hello", encoding="utf-8")
    ident = MOD.payload_identity(payload)
    assert ident["files"] == 2
    assert ident["bytes"] == len(b"exe-bytes") + 5
    assert ident["exe"] == "XuanJiZi.exe"
    assert len(ident["exe_sha256"]) == 64


def test_payload_identity_without_exe(tmp_path):
    payload = tmp_path / "XuanJiZi"
    payload.mkdir()
    (payload / "readme.txt").write_text("x", encoding="utf-8")
    ident = MOD.payload_identity(payload)
    assert ident["files"] == 1
    assert "exe_sha256" not in ident


def test_summarize_all_pass():
    steps = [{"name": "a", "exit": 0}, {"name": "b", "exit": 0}]
    report = MOD.summarize(steps, {"files": 1, "bytes": 1})
    assert report["result"] == "PASS"
    assert report["failed"] == []


def test_summarize_lists_failed_steps():
    steps = [{"name": "a", "exit": 0}, {"name": "b", "exit": 1}, {"name": "c", "exit": 2}]
    report = MOD.summarize(steps, {"files": 1, "bytes": 1})
    assert report["result"] == "FAIL"
    assert report["failed"] == ["b", "c"]


def test_json_report_roundtrips(tmp_path):
    steps = [{"name": "a", "exit": 1}]
    report = MOD.summarize(steps, {"files": 2, "bytes": 3})
    out = tmp_path / "rc.json"
    out.write_text(json.dumps(report, ensure_ascii=False), encoding="utf-8")
    loaded = json.loads(out.read_text(encoding="utf-8"))
    assert loaded["failed"] == ["a"]
    assert loaded["payload"]["files"] == 2
