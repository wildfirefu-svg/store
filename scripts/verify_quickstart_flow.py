"""Run documented chart/data-management HTTP flows in a dedicated local database.

No model calls; this does not validate chat, PDF, GUI, installers or interpretation.
Records successful actual requests, snapshot contents and child/source identities.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

PROJECT_ROOT = next(p for p in Path(__file__).resolve().parents if (p / "api_server.py").is_file())
START_TIMEOUT_SECONDS = 60
EXERCISED = [
    ("GET", "/"), ("GET", "/api/health"), ("POST", "/api/chart"),
    ("POST", "/api/chart/candidates"), ("GET", "/api/charts"),
    ("GET", "/api/charts/{chart_id}/data"), ("GET", "/api/charts/{chart_id}/export"),
    ("POST", "/api/admin/backup"), ("POST", "/api/admin/backup/download"),
    ("POST", "/api/admin/restore"), ("POST", "/api/clients"),
    ("GET", "/api/admin/audit"),
    ("GET", "/api/clients/{client_id}"), ("DELETE", "/api/clients/{client_id}"),
    ("POST", "/api/clients/{client_id}/charts/{chart_id}"),
    ("DELETE", "/api/charts/{chart_id}"),
    ("GET", "/api/auth/status"), ("POST", "/api/auth/login"), ("POST", "/api/auth/logout"),
    ("POST", "/api/charts/save"),
    ("GET", "/api/charts/{chart_id}/versions"),
    ("GET", "/api/charts/{chart_id}/versions/{version}"),
    ("GET", "/api/archives/{archive_id}"),
]
DOC_ENDPOINT_RE = re.compile(r"`(GET|POST|DELETE|PUT)\s+(/api/[A-Za-z0-9_\-{}/]+)`")
REQUEST_TRACE: list[dict] = []
AUTH_HEADERS: dict[str, str] = {}


def documented_endpoints():
    return {pair for doc in (PROJECT_ROOT / "docs/user").glob("*.md")
            for pair in DOC_ENDPOINT_RE.findall(doc.read_text(encoding="utf-8"))}


def doc_script_gaps(exercised):
    """Only explicit backtick METHOD/path clauses are obligations of this check."""
    return [f"{m} {p}" for m, p in sorted(documented_endpoints() - set(exercised))]


def _record(method, url, status):
    path = urllib.parse.urlsplit(url).path
    normalized = path
    for expected_method, template in EXERCISED:
        pattern = re.sub(r"\\\{[a-z_]+\\\}", "[^/]+", re.escape(template))
        if method == expected_method and re.fullmatch(pattern, path):
            normalized = template
            break
    REQUEST_TRACE.append({"method": method, "path": path, "template": normalized, "status": status})


def request_raw(method, url, timeout=20.0, payload=None):
    headers = {"Accept": "application/json", **AUTH_HEADERS}
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    # Ignore inherited proxy settings for the dedicated loopback service.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        response = opener.open(req, timeout=timeout)
    except urllib.error.HTTPError as exc:
        response = exc
    with response:
        status, result_headers, body = response.code, dict(response.headers), response.read()
    _record(method, url, status)
    return status, result_headers, body


def request_json(method, url, payload=None, timeout=20.0):
    status, _, body = request_raw(method, url, timeout, payload)
    return status, json.loads(body)


def _as_list(payload):
    if not isinstance(payload, list) or any(not isinstance(i, dict) or not isinstance(i.get("chart_id"), str) for i in payload):
        raise ValueError("Expected a chart list with chart_id fields")
    ids = [i["chart_id"] for i in payload]
    if any(not i for i in ids) or len(ids) != len(set(ids)):
        raise ValueError("Invalid/duplicate chart ids")
    return payload


def _db_snapshot(path, chart_id):
    conn = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        conn.row_factory = sqlite3.Row
        if conn.execute("PRAGMA integrity_check").fetchall()[0][0] != "ok":
            raise ValueError("SQLite integrity_check failed")
        tables = ("charts", "chart_versions", "chat_history", "reports", "analysis_archives")
        result = {t: [dict(r) for r in conn.execute(f"SELECT * FROM {t} WHERE chart_id=? ORDER BY rowid", (chart_id,))]
                  for t in tables}
        result["archive_events"] = [dict(r) for r in conn.execute(
            "SELECT * FROM archive_events WHERE archive_id IN (SELECT id FROM analysis_archives WHERE chart_id=?) ORDER BY id", (chart_id,))]
        return result
    finally:
        conn.close()


def _seed_fixture(db, chart_id):
    conn = sqlite3.connect(db)
    try:
        conn.execute("PRAGMA foreign_keys=ON")
        conn.executemany("INSERT INTO chat_history(chart_id,role,text) VALUES (?,'user',?)",
                         [(chart_id, f"message-{i}") for i in range(501)])
        conn.execute("INSERT INTO reports(chart_id,tab_id,content) VALUES (?,'overview','known-report')", (chart_id,))
        conn.executemany("INSERT INTO analysis_archives(id,chart_id,condition_key,narrative_text,structured_json) VALUES (?,?,?,?,?)",
                         [(f"fixture-{i}", chart_id, f"key-{i}", f"narrative-{i}", json.dumps({"fixture": i})) for i in range(205)])
        conn.executemany("INSERT INTO archive_events(archive_id,to_status,reason) VALUES (?,'candidate','fixture')",
                         [(f"fixture-{i}",) for i in range(205)])
        conn.commit()
    finally:
        conn.close()


def _check_export(bundle, chart, snapshot):
    assert isinstance(bundle, dict) and bundle.get("export_version") == 1
    assert bundle.get("chart") == chart
    expected_archives = []
    for row in reversed(snapshot["analysis_archives"]):
        row = dict(row)
        for key in ("structured_json", "evidence_json", "condition_factors"):
            row[key] = json.loads(row[key])
        expected_archives.append(row)
    assert bundle.get("archives") == expected_archives
    assert bundle.get("chat_history") == [{k: r[k] for k in ("role", "text", "tool")} for r in snapshot["chat_history"]]
    assert bundle.get("reports") == {r["tab_id"]: r["content"] for r in snapshot["reports"]}


def _check_backup(path, sha, chart_id, snapshot):
    assert isinstance(sha, str) and re.fullmatch(r"[a-f0-9]{64}", sha)
    raw = path.read_bytes()
    assert raw.startswith(b"SQLite format 3\x00") and hashlib.sha256(raw).hexdigest() == sha
    assert _db_snapshot(path, chart_id) == snapshot


def with_headers(fn):
    """Run fn(previous) with AUTH_HEADERS swapped by fn itself; always restore."""
    saved = dict(AUTH_HEADERS)
    try:
        fn(AUTH_HEADERS)
    finally:
        AUTH_HEADERS.clear()
        AUTH_HEADERS.update(saved)


def _auth_flow(base, headers):
    bearer = dict(headers)

    def sole_cookie(cookie):
        headers.clear()
        headers["Cookie"] = cookie
        return headers

    headers.clear()  # anonymous
    status, body = request_json("GET", base + "/api/auth/status")
    assert status == 200 and body.get("auth_required") is True and body.get("authenticated") is False
    status, _ = request_json("POST", base + "/api/auth/login", {"key": "wrong-key"})
    assert status == 401
    headers.clear()
    headers.update(bearer)
    key = bearer["Authorization"].removeprefix("Bearer ")
    status, raw_headers, _ = request_raw("POST", base + "/api/auth/login", payload={"key": key})
    assert status == 200, f"login expected 200, got {status}"
    cookie_header = {k.lower(): v for k, v in raw_headers.items()}.get("set-cookie", "")
    cookie = cookie_header.split(";", 1)[0]
    assert cookie and "httponly" in cookie_header.lower(), cookie_header
    sole_cookie(cookie)
    status, body = request_json("GET", base + "/api/auth/status")
    assert status == 200 and body.get("authenticated") is True
    status, _ = request_json("GET", base + "/api/charts")
    assert status == 200, f"session-only charts expected 200, got {status}"
    status, _ = request_json("POST", base + "/api/auth/logout")
    assert status == 200
    status, _ = request_json("GET", base + "/api/charts")
    assert status == 401, f"revoked session expected 401, got {status}"
    headers.clear()
    headers.update(bearer)


def exercise_flow(base, root, step):
    db = root / "bazi_data.db"
    def call(method, path, payload=None, expected=200):
        status, body = request_json(method, base + path, payload)
        assert status == expected, f"{method} {path}: expected {expected}, got {status}"
        return body
    status, _, body = request_raw("GET", base + "/")
    assert status == 200 and b"<html" in body.lower()
    step("homepage")
    with_headers(lambda headers: _auth_flow(base, headers))
    step("auth: public status / wrong-key 401 / session issue+use+revocation")
    birth = dict(year=1993, month=7, day=15, hour=14, minute=0, gender="male", location="北京")
    chart = call("POST", "/api/chart", birth)
    cid = chart.get("chart_id")
    assert isinstance(cid, str) and cid and chart.get("four_pillars")
    data = call("GET", f"/api/charts/{cid}/data")
    assert data.get("version") == 1 and data.get("chart_id") == cid
    step("create/read chart")
    _seed_fixture(db, cid)
    snapshot = _db_snapshot(db, cid)
    _check_export(call("GET", f"/api/charts/{cid}/export"), data, snapshot)
    step("complete export: 205 archives / 501 messages / report")
    assert call("POST", "/api/chart/candidates", {**birth, "hour_unknown": True}).get("count") == 13
    step("unknown-time candidates")
    backup_path = root / "manual-backup.db"
    backup = call("POST", "/api/admin/backup", {"path": str(backup_path)})
    _check_backup(backup_path, backup.get("sha256"), cid, snapshot)
    step("manual backup bytes/SHA/SQLite/content")
    status, headers, body = request_raw("POST", base + "/api/admin/backup/download")
    assert status == 200
    downloaded = root / "downloaded-backup.db"
    with downloaded.open("xb") as stream:
        stream.write(body)
    _check_backup(downloaded, {k.lower(): v for k, v in headers.items()}.get("x-backup-sha256"), cid, snapshot)
    step("downloaded backup bytes/SHA/SQLite/content")
    assert {r["chart_id"] for r in _as_list(call("GET", "/api/charts"))} == {cid}
    call("DELETE", f"/api/charts/{cid}")
    call("GET", f"/api/charts/{cid}/data", expected=404)
    sentinel = call("POST", "/api/chart", {**birth, "day": 16})["chart_id"]
    assert sentinel and sentinel != cid
    sentinel_data = call("GET", f"/api/charts/{sentinel}/data")
    assert sentinel_data["chart_id"] == sentinel
    step("mutate after backup: original gone / sentinel exists")
    restored = call("POST", "/api/admin/restore", {"path": str(backup_path)})
    assert restored.get("status") == "ok"
    pre = Path(restored["pre_restore_backup"]).resolve()
    assert pre.is_relative_to(root.resolve()) and pre.is_file()
    assert _db_snapshot(pre, cid)["charts"] == []
    assert _db_snapshot(pre, sentinel)["charts"]
    assert call("GET", f"/api/charts/{cid}/data") == data
    call("GET", f"/api/charts/{sentinel}/data", expected=404)
    assert _db_snapshot(db, cid) == snapshot
    step("restore baseline / remove sentinel / inspect pre-restore copy")
    client = call("POST", "/api/clients", {"name": "flow-fixture", "notes": "known-sentinel"})
    client_id = client.get("id")
    assert isinstance(client_id, str) and client_id
    persisted = call("GET", f"/api/clients/{client_id}")
    assert persisted.get("name") == "flow-fixture" and persisted.get("notes") == "known-sentinel"
    call("POST", f"/api/clients/{client_id}/charts/{cid}")
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT client_id,chart_id FROM client_charts WHERE client_id=?",
                            (client_id,)).fetchall() == [(client_id, cid)]
    step("create/read/link client")
    call("DELETE", f"/api/clients/{client_id}")
    call("GET", f"/api/clients/{client_id}", expected=404)
    assert call("GET", f"/api/charts/{cid}/data") == data
    assert _db_snapshot(db, cid) == snapshot
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT count(*) FROM client_charts WHERE client_id=?", (client_id,)).fetchone()[0] == 0
    step("delete client unlinks metadata and preserves chart/history")
    # G(d)（e466 §4）读回：命盘版本身份、旧版内容不变、档案归属。
    v1 = call("GET", f"/api/charts/{cid}/data")
    assert v1.get("version") == 1
    listed = call("GET", f"/api/charts/{cid}/versions")
    assert listed["chart_id"] == cid and listed["current_version"] == 1
    assert [v["version"] for v in listed["versions"]] == [1]
    assert listed["versions"][0]["is_current"] is True and len(listed["versions"][0]["content_hash"]) == 12
    changed = dict(v1["chart_data"])
    changed["flow_marker"] = "v2"
    call("POST", "/api/charts/save", {"chart_id": cid, "name": v1.get("name") or "flow-fixture",
                                      "birth_info": v1["birth_info"], "chart_data": changed})
    v2 = call("GET", f"/api/charts/{cid}/data")
    assert v2.get("version") == 2 and v2["chart_data"].get("flow_marker") == "v2"
    listed = call("GET", f"/api/charts/{cid}/versions")
    assert listed["current_version"] == 2
    assert [v["version"] for v in listed["versions"]] == [2, 1]
    assert [v["is_current"] for v in listed["versions"]] == [True, False]
    old = call("GET", f"/api/charts/{cid}/versions/1")
    assert old["is_current"] is False and old["chart_data"] == v1["chart_data"]
    assert old["birth_info"] == v1["birth_info"] and old["version"] == 1
    call("GET", f"/api/charts/{cid}/versions/9", expected=404)
    recall = call("GET", "/api/archives/fixture-0")
    assert recall["id"] == "fixture-0" and recall["chart_id"] == cid
    assert recall["narrative_text"] == "narrative-0"
    call("GET", "/api/archives/missing-archive", expected=404)
    step("G(d): chart versions identity / immutable old version / archive ownership")
    call("DELETE", f"/api/charts/{cid}")
    call("GET", f"/api/charts/{cid}/data", expected=404)
    assert _as_list(call("GET", "/api/charts")) == []
    assert all(not rows for rows in _db_snapshot(db, cid).values())
    step("explicit chart deletion removes selected chart data")
    audit = call("GET", "/api/admin/audit")
    assert isinstance(audit, list) and all(isinstance(row, dict) for row in audit)
    assert any(row.get("action") == "restore_done" for row in audit)
    step("read back audit metadata for the completed restore")
    actual = {(r["method"], r["template"]) for r in REQUEST_TRACE if 200 <= r["status"] < 300}
    gaps = doc_script_gaps(actual)
    assert not gaps, f"Documented endpoints not actually called successfully: {gaps}"
    step("actual successful request trace covers explicit documented endpoints")


def _source_identity():
    names = ["scripts/verify_quickstart_flow.py", "api_server.py", "data_store.py", "config.py", "user_data.py"]
    names += [p.relative_to(PROJECT_ROOT).as_posix() for p in sorted((PROJECT_ROOT / "docs/user").glob("*.md"))]
    return {name: hashlib.sha256((PROJECT_ROOT / name).read_bytes()).hexdigest() for name in names}


def main():
    REQUEST_TRACE.clear()
    root = Path(tempfile.mkdtemp(prefix="quickstart_flow_"))
    env = os.environ.copy()
    token = secrets.token_urlsafe(32)
    AUTH_HEADERS.clear()
    AUTH_HEADERS["Authorization"] = "Bearer " + token
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    env.update(BAZI_API_PORT=str(port), BAZI_API_HOST="127.0.0.1", BAZI_DB_PATH=str(root / "bazi_data.db"),
               LOCALAPPDATA=str(root / "localappdata"), XDG_DATA_HOME=str(root / "xdg"),
               BAZI_API_KEY=token, DEEPSEEK_API_KEY="", ANTHROPIC_API_KEY="", BAZI_LOG_FILE=str(root / "api.log"))
    before = _source_identity()
    report = {"status": "RUNNING", "root": str(root), "source_before": before, "steps": [],
              "scope": "local HTTP chart/data management only", "model_calls": 0}
    python = PROJECT_ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    command = [str(python) if python.is_file() else sys.executable, "-B", "api_server.py"]
    proc = None
    try:
        with (root / "server.log").open("xb") as log:
            proc = subprocess.Popen(command, cwd=PROJECT_ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
            report.update(command=command, child_pid=proc.pid)
            base = f"http://127.0.0.1:{port}"
            deadline = time.monotonic() + START_TIMEOUT_SECONDS
            while True:
                if proc.poll() is not None:
                    raise RuntimeError(f"Dedicated server exited early: {proc.returncode}")
                try:
                    status, body = request_json("GET", base + "/api/health", timeout=2)
                    if status == 200 and isinstance(body, dict) and body.get("status"):
                        break
                except (OSError, ValueError):
                    pass
                if time.monotonic() >= deadline:
                    raise RuntimeError("Dedicated server health timeout")
                time.sleep(0.2)
            def step(name):
                report["steps"].append(name)
                print(f"[PASS] {name}")
            exercise_flow(base, root, step)
            assert proc.poll() is None
            report["status"] = "PASS"
    except (AssertionError, OSError, ValueError, KeyError, RuntimeError) as exc:
        report.update(status="FAIL", error=f"{type(exc).__name__}: {exc}")
        print("[FAIL] " + report["error"])
    finally:
        if proc is not None:
            if proc.poll() is None:
                proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=10)
            report["child_exit_code"] = proc.returncode
        AUTH_HEADERS.clear()
        report["source_after"] = _source_identity()
        if before != report["source_after"]:
            report.update(status="FAIL", error="Source changed during the run")
        report["requests"] = REQUEST_TRACE
        raw = (json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        with (root / "flow-result.json").open("xb") as stream:
            stream.write(raw)
        print(f"RESULT: {report['status']} evidence={root / 'flow-result.json'}")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
