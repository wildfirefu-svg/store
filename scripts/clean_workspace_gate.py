"""clean_workspace_gate.py — clean-workspace gate producing authoritative local test evidence.

Implements the A1.5 clean-workspace gate protocol (v1.1): snapshot-isolated
execution, repo-level lock, artifact chain, collection verification, JUnit
projection cross-check, backend policy enforcement, outcome taxonomy.

Design-phase note: this module is profile-agnostic. The formal A2 profile is
frozen elsewhere; protocol_test uses synthetic profiles and always forces
authoritative_merge_gate=false.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

SCHEMA_VERSION = "1.3"
GATE_NAME = "non_e2e_full_suite"
LOCK_NAME = "clean_workspace_gate.lock"
LOCK_LEASE_SECONDS = 3600
_PLUGIN_SOURCE_PATH = Path(__file__).with_name("gate_conftest_plugin.py")
PYTEST_KNOWN_RCS = {0, 1, 2, 3, 4, 5}
COVERAGE_NOTE = (
    "Isolation covers checked-out/copied regular files only; refs and the "
    "interpreter/backend are bind-and-detect, not isolated. Polling is "
    "diagnostic: a violation is positive evidence (gate invalid), zero "
    "violations prove nothing. Endpoint equality is not in-run freeze proof. "
    "Abnormal exits carry no inferred cause. SQLite diagnostics act on copies "
    "only. Legacy receipt a6d5e0c/b9745b3 is explicitly excluded."
)


class GateError(Exception):
    """Structured gate failure. `code` is REFUSED:* or SETUP_ERROR."""

    def __init__(self, code: str, message: str, detail: dict | None = None):
        super().__init__(message)
        self.code = code
        self.detail = detail or {}


# ---------------------------------------------------------------- utilities

def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def atomic_write(path: Path, data: bytes) -> None:
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def write_manifest(instance_dir: Path, name: str, obj) -> str:
    data = canonical(obj)
    atomic_write(instance_dir / name, data)
    return sha256_bytes(data)


def git(repo: Path | str, *args: str, check: bool = True) -> bytes:
    env = {**os.environ, "LC_ALL": "C"}
    proc = subprocess.run(["git", "-C", str(repo), *args],
                          capture_output=True, env=env)
    if check and proc.returncode != 0:
        raise GateError("SETUP_ERROR",
                        f"git {' '.join(args)} rc={proc.returncode}: "
                        f"{proc.stderr.decode('utf-8', 'replace')[:400]}")
    return proc.stdout


def git_text(repo: Path | str, *args: str) -> str:
    out = git(repo, *args)
    if out.endswith(b"\n"):
        out = out[:-1]
    return out.decode("utf-8")


# --------------------------------------------------------------------- lock

def _pid_alive(pid: int) -> bool:
    if pid is None or pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        k32 = ctypes.windll.kernel32
        # PROCESS_QUERY_LIMITED_INFORMATION
        h = k32.OpenProcess(0x1000, False, int(pid))
        if h:
            try:
                code = ctypes.c_ulong()
                if k32.GetExitCodeProcess(h, ctypes.byref(code)):
                    # STILL_ACTIVE=259; a terminated process whose handles are
                    # still open elsewhere (zombie) is NOT alive.
                    return code.value == 259
                return True  # cannot determine -> fail-closed
            finally:
                k32.CloseHandle(h)
        # 87 = ERROR_INVALID_PARAMETER (no such pid); anything else (incl.
        # access denied) is fail-closed alive.
        return int(k32.GetLastError()) != 87
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except OSError:
        return True


def acquire_lock(common_dir: Path) -> Path:
    lock = common_dir / LOCK_NAME
    while True:
        try:
            fd = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            try:
                meta = json.loads(lock.read_text(encoding="utf-8"))
            except Exception:
                meta = {}
            stale = (time.time() - float(meta.get("start", 0)) > LOCK_LEASE_SECONDS
                     and not _pid_alive(int(meta.get("pid", -1))))
            if stale:
                lock.unlink(missing_ok=True)
                continue
            raise GateError("REFUSED:RUN_IN_PROGRESS",
                            f"gate lock held: {lock} by pid {meta.get('pid')}")
        os.write(fd, json.dumps({"pid": os.getpid(), "start": time.time(),
                                 "owner": f"p{os.getpid()}"}).encode())
        os.close(fd)
        return lock


# --------------------------------------------------------------- forensics

def capture_forensics(repo: Path) -> dict:
    return {
        "head_oid": git_text(repo, "rev-parse", "HEAD"),
        "porcelain_bytes": git(repo, "status", "--porcelain=v1", "-z"),
        "diff_bytes": git(repo, "diff", "HEAD", "--binary"),
        "refs_bytes": git(repo, "show-ref", "--head", "-d"),
    }


def untracked_paths(porcelain: bytes) -> list[str]:
    out = []
    for entry in porcelain.split(b"\0"):
        if entry.startswith(b"?? "):
            out.append(entry[3:].decode("utf-8"))
    return sorted(out)


# ------------------------------------------------------------- substitution

_VAR_RE = re.compile(r"\{[a-z_]+\}")


def substitute(value: str, varmap: dict[str, str]) -> str:
    def repl(m):
        name = m.group(0)
        if name not in varmap:
            raise GateError("SETUP_ERROR", f"unknown template variable {name!r}")
        return varmap[name]
    out = _VAR_RE.sub(repl, value)
    if "{" in out or "}" in out:
        raise GateError("SETUP_ERROR", f"residual braces after substitution in {value!r}")
    return out


def env_fingerprint(env: dict[str, str]) -> str:
    items = sorted(f"{k}={v}" for k, v in env.items())
    return sha256_bytes("\n".join(items).encode("utf-8"))


# ------------------------------------------------------------ path handling

def resolve(path: str) -> Path:
    return Path(path).resolve()


def ensure_under(child: Path, root: Path, what: str) -> None:
    try:
        child.relative_to(root)
    except ValueError:
        raise GateError("REFUSED:EVIDENCE_DIR",
                        f"{what} escapes approved root: {child} not under {root}")


def validate_paths(paths: dict) -> dict:
    repo = resolve(paths["repo_root"])
    ev = resolve(paths["evidence_root"])
    sc = resolve(paths["scratch_root"])
    for label, root in (("evidence_root", ev), ("scratch_root", sc)):
        if not root.is_dir():
            raise GateError("REFUSED:EVIDENCE_DIR", f"{label} missing: {root}")
        if root == repo or repo in root.parents or root in repo.parents:
            raise GateError("REFUSED:EVIDENCE_DIR",
                            f"{label} must be strictly outside repo_root: {root}")
    return {"repo": repo, "evidence": ev, "scratch": sc}


# --------------------------------------------------------- external inputs

def _file_state(path: Path) -> dict:
    if not path.exists():
        return {"present": False, "empty": None, "size": None, "sha256": None}
    data = path.read_bytes()
    return {"present": True, "empty": len(data) == 0, "size": len(data),
            "sha256": sha256_bytes(data), "_bytes": data}


def _public_state(st: dict) -> dict:
    return {k: v for k, v in st.items() if not k.startswith("_")}


def capture_external_inputs(repo: Path, entries: list, interval_s: float) -> dict:
    captured = {}
    for entry in entries:
        suffixes = [""] + [sc["suffix"] for sc in entry.get("sidecars", [])]
        paths = {sfx: repo / (entry["source_path"] + sfx) for sfx in suffixes}

        def snap():
            return {sfx: _file_state(p) for sfx, p in paths.items()}

        t0 = snap()
        if interval_s > 0:
            time.sleep(interval_s)
        t1 = snap()
        if {k: _public_state(v) for k, v in t0.items()} != {k: _public_state(v) for k, v in t1.items()}:
            raise GateError("REFUSED:INPUT_UNSTABLE",
                            f"external input changed between T0/T1: {entry['source_path']}")
        wal = t0.get("-wal")
        if wal and wal["present"] and not wal["empty"]:
            raise GateError("REFUSED:INPUT_UNSTABLE",
                            f"wal not empty at capture: {entry['source_path']}-wal")
        expected = {entry["source_path"] + sfx:
                    (entry["expected"] if sfx == "" else
                     next((sc["expected"] for sc in entry.get("sidecars", [])
                           if sc["suffix"] == sfx), None))
                    for sfx in suffixes}
        for sfx, st in t0.items():
            exp = expected[entry["source_path"] + sfx]
            if exp is None:
                raise GateError("REFUSED:INPUT_IDENTITY_MISMATCH",
                                f"unexpected sidecar capture {sfx}")
            if _public_state(st) != exp:
                raise GateError("REFUSED:INPUT_IDENTITY_MISMATCH",
                                f"{entry['source_path']}{sfx}: got {_public_state(st)} expected {exp}")
        captured[entry["id"]] = {
            "entry": entry,
            "bytes": {sfx: (st.get("_bytes") if st["present"] else None)
                      for sfx, st in t0.items()},
            "states": {sfx: _public_state(st) for sfx, st in t0.items()},
        }
    return captured


def _git_common_dir(repo: Path) -> Path:
    raw = git_text(repo, "rev-parse", "--git-common-dir")
    p = Path(raw)
    if not p.is_absolute():
        p = repo / p  # git returns repo-relative paths (e.g. ".git")
    return p.resolve()


def compute_flags(phase: str, profile_id: str, gate_valid: bool,
                  outcome: str, rc) -> tuple[bool, str]:
    """Single source of truth for (authoritative_merge_gate, evidence_level).

    authoritative requires a formal phase on a non-protocol_test profile plus
    a valid gate and a green completed run. protocol_test profiles can never
    publish authoritative evidence, whatever their phase says.
    """
    authoritative_allowed = phase == "formal" and profile_id != "protocol_test"
    authoritative = bool(authoritative_allowed and gate_valid
                         and outcome == "completed" and rc == 0)
    if not authoritative_allowed:
        return False, "protocol_test"
    if not gate_valid:
        return False, "invalid"
    if outcome == "completed" and rc == 0:
        return True, "authoritative"
    return False, "authoritative_failure"


def verify_receipt(instance_dir) -> dict:
    """Independent re-verification of an instance dir against its receipt.

    Rules (fail-closed): a recorded SHA must match the file's current bytes;
    a file without a recorded binding is rejected; bindings required for the
    receipt's kind/outcome (junit+events for a completed pytest run, all
    manifests always; collection only for pytest) must be present. Deleting a
    binding from the receipt does NOT lift verification.
    """
    inst = Path(instance_dir)
    receipt = json.loads((inst / "receipt.json").read_bytes())
    kind = receipt.get("kind")
    outcome = receipt.get("outcome")
    checks = []
    ok = True

    def record(artifact, passed, reason=None):
        checks.append({"artifact": artifact, "ok": bool(passed), "reason": reason})

    for name, key, required in (
            ("start.manifest.json", "start_sha256", True),
            ("snapshot.manifest.json", "snapshot_sha256", True),
            ("collection.artifact.json", "collection_sha256", kind == "pytest"),
            ("run.manifest.json", "run_sha256", True),
            ("post.manifest.json", "post_sha256", True)):
        recorded = receipt.get("artifacts", {}).get(key)
        if recorded is None:
            if required:
                record(name, False, "missing_required_binding")
                ok = False
            continue
        match = (inst / name).exists() and sha256_file(inst / name) == recorded
        record(name, match, None if match else "sha_mismatch")
        ok &= bool(match)
    for fname, field in (("junit.xml", "junit"), ("events.jsonl", "events")):
        recorded = (receipt.get(field) or {}).get("sha256")
        exists = (inst / fname).exists()
        if recorded is not None:
            match = exists and sha256_file(inst / fname) == recorded
            record(fname, match, None if match else "sha_mismatch")
            ok &= bool(match)
        elif exists:
            record(fname, False, "binding_absent_but_file_exists")
            ok = False
        elif kind == "pytest" and outcome == "completed":
            record(fname, False, "missing_required_binding")
            ok = False
    return {"ok": ok and bool(checks), "checks": checks}


# ------------------------------------------------------- profile validations

def validate_toolchain(profile: dict) -> None:
    """Verify the ACTUALLY executed gate file and the ACTUALLY loaded plugin
    source against the profile's pinned hashes — before any lock, snapshot or
    subprocess. Wrong values refuse the run."""
    want_gate = profile.get("gate_source_sha256")
    if want_gate is not None and sha256_file(Path(__file__).resolve()) != want_gate:
        raise GateError("REFUSED:TOOLCHAIN_MISMATCH",
                        "gate source sha256 does not match profile pin")
    want_plugin = profile.get("gate_plugin_source_sha256")
    if want_plugin is not None and sha256_file(_PLUGIN_SOURCE_PATH) != want_plugin:
        raise GateError("REFUSED:TOOLCHAIN_MISMATCH",
                        "gate plugin source sha256 does not match profile pin")


def _find_pending(obj, path="$") -> list[str]:
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if (k == "status" or k.endswith("_status")) and isinstance(v, str) \
                    and "pending" in v.lower():
                out.append(f"{path}.{k}={v}")
            out += _find_pending(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            out += _find_pending(v, f"{path}[{i}]")
    return out


def validate_formal_profile(profile: dict) -> None:
    """Candidate profiles may lack only formal-specific freeze bindings; the
    formal entry must mechanically refuse profiles with missing/placeholder/
    pending required bindings. expected_head stays a legal runtime binding
    (value null + required_at run) and is not a freeze field."""
    if profile.get("phase") != "formal":
        return
    problems = []
    for k in ("evidence_root", "scratch_root", "repo_root"):
        v = profile.get("paths", {}).get(k)
        if not v or "<" in str(v) or "待" in str(v):
            problems.append(f"paths.{k}")
    interp = profile.get("interpreter") or {}
    for k in ("path", "exe_sha256", "version"):
        if not interp.get(k):
            problems.append(f"interpreter.{k}")
    pv = profile.get("pytest_version")
    if not (pv.get("value") if isinstance(pv, dict) else pv):
        problems.append("pytest_version")
    if not profile.get("gate_source_sha256"):
        problems.append("gate_source_sha256")
    if not profile.get("gate_plugin_source_sha256"):
        problems.append("gate_plugin_source_sha256")
    bp = profile.get("backend_policy") or {}
    ai = bp.get("allowed_interpreters") or []
    if not ai or any(not e.get("path") or not e.get("exe_sha256") for e in ai):
        problems.append("backend_policy.allowed_interpreters")
    bsr = bp.get("backend_self_report") or {}
    if not bsr.get("version") or not bsr.get("bridge_module_sha256"):
        problems.append("backend_policy.backend_self_report")
    ml = profile.get("consumed_inputs", {}).get("member_list") or {}
    if not ml.get("path") or not ml.get("sha256"):
        problems.append("consumed_inputs.member_list")
    ec = profile.get("expected_collection") or {}
    if not ec.get("path") or not ec.get("sha256") or not ec.get("commit"):
        problems.append("expected_collection")
    problems += _find_pending(profile)
    if problems:
        raise GateError("REFUSED:BINDING",
                        "formal profile has unresolved bindings",
                        {"missing": problems})


def load_member_list(profile: dict) -> tuple[list[str], dict | None]:
    """Single read of the member-list artifact, raw-byte SHA verification,
    then consumption of the same verified bytes. Returns (paths, binding)."""
    ml = profile.get("consumed_inputs", {}).get("member_list")
    if not ml:
        return profile.get("consumed_inputs", {}).get("paths", []), None
    raw = Path(ml["path"]).read_bytes()
    if sha256_bytes(raw) != ml["sha256"]:
        raise GateError("REFUSED:BINDING", "member list sha256 mismatch")
    doc = json.loads(raw.decode("utf-8"))
    if isinstance(doc, dict):
        members = doc.get("members")
    else:
        members = doc
    if not isinstance(members, list) or not all(isinstance(m, str) for m in members):
        raise GateError("REFUSED:BINDING", "member list artifact not a list of paths")
    for m in members:
        if Path(m).is_absolute() or ".." in Path(m).parts or m.startswith("/"):
            raise GateError("REFUSED:BINDING",
                            f"member path absolute or escaping: {m!r}")
    return [Path(m).as_posix() for m in members], {"path": ml["path"],
                                                   "sha256": ml["sha256"],
                                                   "members": len(members)}


def load_expected_collection(profile: dict, oid: str) -> tuple[Counter | None, dict | None]:
    """Single read + SHA verification + commit binding of the expected
    collection artifact; the nodeid multiset (duplicates preserved) is
    consumed from the same verified bytes."""
    ec = profile.get("expected_collection")
    if not ec:
        return None, None
    raw = Path(ec["path"]).read_bytes()
    if sha256_bytes(raw) != ec["sha256"]:
        raise GateError("REFUSED:BINDING", "expected collection sha256 mismatch")
    doc = json.loads(raw.decode("utf-8"))
    if doc.get("commit") != ec["commit"] or ec["commit"] != oid:
        raise GateError("REFUSED:BINDING",
                        "expected collection artifact commit does not match tested commit")
    nodeids = doc.get("nodeids")
    if not isinstance(nodeids, list) or not all(isinstance(n, str) for n in nodeids):
        raise GateError("REFUSED:BINDING", "expected collection artifact malformed")
    return Counter(nodeids), {"path": ec["path"], "sha256": ec["sha256"],
                              "commit": ec["commit"], "nodeids": len(nodeids)}


# ------------------------------------------------------------------ poller

class Poller(threading.Thread):
    def __init__(self, targets: list[tuple[str, object]], interval: float):
        super().__init__(daemon=True)
        self.targets = targets  # (label, callable()->bytes|None)
        self.interval = max(interval, 0.05)
        self.stop_flag = threading.Event()
        self.violations: list[dict] = []
        self.polls = 0
        self._baseline = self._read_all()

    def _read_all(self):
        out = {}
        for label, fn in self.targets:
            try:
                data = fn()
            except Exception:
                data = None
            out[label] = sha256_bytes(data) if data is not None else None
        return out

    def run(self):
        while not self.stop_flag.wait(self.interval):
            self.polls += 1
            cur = self._read_all()
            for label, h in cur.items():
                if h != self._baseline[label]:
                    self.violations.append({"label": label, "poll": self.polls,
                                            "t": time.time()})

    def stop(self):
        self.stop_flag.set()


# ----------------------------------------------------------------- snapshot

def create_snapshot(repo: Path, snap: Path, head_oid: str, nohooks_dir: Path) -> None:
    # Single-use empty hooks dir owned by this instance, only on the snapshot
    # creation command (adjudicated: post-checkout telemetry hook's msys
    # runtime cannot start under the Low-IL chain; no persistent config change,
    # no repo-wide prune).
    nohooks_dir.mkdir(parents=True, exist_ok=True)
    git(repo, "-c", f"core.hooksPath={nohooks_dir}",
        "worktree", "add", "--detach", str(snap), head_oid)
    if git_text(snap, "rev-parse", "HEAD") != head_oid:
        raise GateError("SETUP_ERROR", "snapshot HEAD mismatch after worktree add")
    if git(snap, "status", "--porcelain=v1", "-z"):
        raise GateError("SETUP_ERROR", "snapshot not clean after worktree add")


def _ls_tree(snap: Path) -> list[tuple[str, str, str]]:
    raw = git(snap, "ls-tree", "-r", "-z", "HEAD")
    out = []
    for entry in raw.split(b"\0"):
        if not entry:
            continue
        meta, path = entry.split(b"\t", 1)
        mode, _typ, oid = meta.decode().split(" ")
        out.append((mode, oid, path.decode("utf-8")))
    return out


def _cat_file_batch(snap: Path, oids: list[str]) -> dict[str, bytes]:
    proc = subprocess.Popen(["git", "-C", str(snap), "cat-file", "--batch"],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    out = {}
    for oid in oids:
        proc.stdin.write(oid.encode() + b"\n")
        proc.stdin.flush()
        header = proc.stdout.readline().decode().strip()
        parts = header.split(" ")
        if len(parts) < 3 or parts[1] != "blob":
            raise GateError("SETUP_ERROR", f"unexpected cat-file header: {header}")
        data = proc.stdout.read(int(parts[2]))
        proc.stdout.read(1)
        out[oid] = data
    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise GateError("SETUP_ERROR", "git cat-file --batch failed")
    return out


def verify_snapshot_bytes(snap: Path) -> dict[str, str]:
    """Per-file verify disk bytes == blob bytes (domain a == domain c).

    Returns {relpath: sha256(disk_bytes)} covering every tracked file.
    """
    entries = _ls_tree(snap)
    blobs = _cat_file_batch(snap, [oid for _m, oid, _p in entries])
    fingerprint = {}
    mismatches = []
    for mode, oid, path in entries:
        if mode not in ("100644", "100755"):
            raise GateError("SETUP_ERROR",
                            f"unsupported tree entry mode {mode} for {path}")
        disk = (snap / path).read_bytes()
        h = sha256_bytes(disk)
        if h != sha256_bytes(blobs[oid]):
            mismatches.append(path)
        fingerprint[path] = h
    if mismatches:
        raise GateError("SETUP_ERROR", "SNAPSHOT_CONTENT_MISMATCH",
                        {"paths": mismatches[:20], "count": len(mismatches)})
    return fingerprint


_ARTIFACT_TOP = {".tmp"}


def _is_declared_artifact(rel: str) -> bool:
    parts = rel.replace("\\", "/").split("/")
    if parts[0] in _ARTIFACT_TOP:
        return True
    if "__pycache__" in parts:
        return True
    return False


def rescan_snapshot(snap: Path, expected: dict[str, str],
                    gate_files: dict[str, str]) -> list[dict]:
    """Post-run snapshot rescan. Returns violation list (empty == clean).

    All non-exempt files must match creation-time expectations in path set and
    byte identity; additions/deletions/modifications are rejected.
    `gate_files` are gate-owned execution inputs checked separately (conftest).
    """
    violations = []
    seen = {}
    for dirpath, dirnames, filenames in os.walk(snap):
        dirnames[:] = [d for d in dirnames if d != ".git"]
        for fn in filenames:
            if fn == ".git":  # worktree gitdir pointer file, not content
                continue
            p = Path(dirpath) / fn
            rel = p.relative_to(snap).as_posix()
            if _is_declared_artifact(rel) or rel in gate_files:
                continue
            seen[rel] = sha256_file(p)
    for rel in sorted(set(expected) | set(seen)):
        if rel not in seen:
            violations.append({"kind": "deleted", "path": rel})
        elif rel not in expected:
            violations.append({"kind": "added", "path": rel})
        elif seen[rel] != expected[rel]:
            violations.append({"kind": "modified", "path": rel})
    for rel, want_sha in gate_files.items():
        p = snap / rel
        if not p.exists():
            violations.append({"kind": "gate_file_deleted", "path": rel})
        elif sha256_file(p) != want_sha:
            violations.append({"kind": "gate_file_modified", "path": rel})
    return violations


# ---------------------------------------------------------------- execution

def resolve_argv(template: list[str], varmap: dict[str, str]) -> list[str]:
    return [substitute(a, varmap) for a in template]


def collection_argv(run_argv: list[str]) -> list[str]:
    out = []
    skip_next = False
    for i, a in enumerate(run_argv):
        if skip_next:
            skip_next = False
            continue
        if a == "--junitxml":
            skip_next = True
            continue
        out.append(a)
    return out + ["--collect-only"]


def kill_tree(pid: int) -> str:
    try:
        if os.name == "nt":
            r = subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)],
                               capture_output=True)
            return "done" if r.returncode == 0 else "failed"
        import signal
        os.killpg(os.getpgid(pid), signal.SIGKILL)
        return "done"
    except Exception:
        return "failed"


def run_process(argv: list[str], cwd: Path, env: dict, watchdog_s: int,
                instance_dir: Path, label: str) -> dict:
    proc = subprocess.Popen(argv, cwd=str(cwd), env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    watchdog_fired = False
    cleanup = "not_needed"
    try:
        out, err = proc.communicate(timeout=watchdog_s)
        rc = proc.returncode
    except subprocess.TimeoutExpired:
        watchdog_fired = True
        cleanup = kill_tree(proc.pid)
        try:
            out, err = proc.communicate(timeout=30)
        except subprocess.TimeoutExpired:
            out, err = b"", b""
        rc = None
    (instance_dir / f"{label}.stdout.bin").write_bytes(out)
    (instance_dir / f"{label}.stderr.bin").write_bytes(err)
    return {"argv": argv, "rc": rc, "watchdog_fired": watchdog_fired,
            "cleanup_result": cleanup,
            "stdout_sha256": sha256_bytes(out), "stderr_sha256": sha256_bytes(err)}


_PROBE_CODE = r"""
import json, sys, os, hashlib, subprocess
rec = {
    "sys_executable": sys.executable,
    "exe_sha256": hashlib.sha256(open(sys.executable, "rb").read()).hexdigest(),
    "python_version": sys.version.split()[0],
    "env_fingerprint": hashlib.sha256(
        "\n".join(sorted(f"{k}={v}" for k, v in os.environ.items()
                         if k not in ("PYTEST_VERSION", "PYTEST_CURRENT_TEST"))).encode()
    ).hexdigest(),
}
try:
    import pytest, _pytest
    rec["pytest_version"] = pytest.__version__
    rec["pytest_pkg_dir"] = os.path.dirname(pytest.__file__)
    rec["_pytest_pkg_dir"] = os.path.dirname(_pytest.__file__)
except Exception:
    rec["pytest_version"] = None
    rec["pytest_pkg_dir"] = None
    rec["_pytest_pkg_dir"] = None
backend = {"importable": False}
try:
    import lunar_calendar as lc
    backend = {"importable": True, "backend_python": getattr(lc, "_IZTRO_PYTHON", None)}
    bp = backend["backend_python"]
    if bp:
        probe = ("import json,hashlib,pathlib,importlib.metadata as m,iztro_py;"
                 "p=pathlib.Path(iztro_py.__file__).parent/'utils'/'calendar.py';"
                 "print(json.dumps({'iztro_version':m.version('iztro_py'),"
                 "'bridge_module_sha256':hashlib.sha256(p.read_bytes()).hexdigest()}))")
        try:
            r = subprocess.run([bp, "-c", probe], capture_output=True, timeout=30,
                               env={**os.environ, "PYTHONIOENCODING": "utf-8"})
            if r.returncode == 0 and r.stdout.strip():
                backend.update(json.loads(r.stdout.decode().strip()))
                backend["iztro_available"] = True
            else:
                backend["iztro_available"] = False
        except Exception:
            backend["iztro_available"] = False
        backend["backend_exe_sha256"] = hashlib.sha256(open(bp, "rb").read()).hexdigest()
    else:
        backend.update({"iztro_available": False, "iztro_version": None,
                        "bridge_module_sha256": None, "backend_exe_sha256": None})
except Exception:
    pass
rec["backend_resolution"] = {"lunar_calendar": backend}
print(json.dumps(rec))
"""


def probe_runtime(python: str, cwd: Path, env: dict) -> dict:
    r = subprocess.run([python, "-c", _PROBE_CODE], capture_output=True,
                       cwd=str(cwd), env=env)
    if r.returncode != 0:
        raise GateError("SETUP_ERROR", f"interpreter probe failed: {r.stderr[:300]!r}")
    return json.loads(r.stdout.decode("utf-8").strip())


# --------------------------------------------------------------- events/JUnit

def parse_events(raw: bytes) -> tuple[list[dict], bool]:
    """Returns (events, truncated). A trailing partial line (writer killed
    mid-write) yields truncated=True; a mid-file bad line is a hard error."""
    events = []
    lines = raw.splitlines()
    for i, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError as e:
            if i == len(lines):
                return events, True
            raise GateError("SETUP_ERROR", f"events.jsonl line {i} unparsable: {e}")
    return events, False


def split_sessions(events: list[dict]) -> list[list[dict]]:
    sessions = []
    cur = None
    for ev in events:
        if ev.get("type") == "runtime_record":
            cur = [ev]
            sessions.append(cur)
        elif cur is not None:
            cur.append(ev)
    return [s for s in sessions if s]


def group_instances(reports: list[dict]) -> dict:
    groups = {}
    for r in reports:
        key = (r["nodeid"], r["run_index"])
        groups.setdefault(key, []).append(r)
    return groups


def validate_and_merge(groups: dict) -> dict:
    """Validate legal phase sequences and merge per-instance outcomes.

    Legal (runner.py): teardown always present; call only when setup passed.
    Merge (gate verdict, failure-first): any phase failed -> failed; no failure
    and setup or call skipped -> skipped; passed requires call passed.
    """
    out = {}
    for (nodeid, ri), reps in groups.items():
        whens = [r["when"] for r in reps]
        if whens[0] != "setup" or whens[-1] != "teardown":
            raise GateError("SETUP_ERROR", "EVENT_SEQUENCE_ERROR",
                            {"nodeid": nodeid, "run_index": ri, "whens": whens})
        phases = {r["when"]: r for r in reps}
        if len(phases) != len(reps):
            raise GateError("SETUP_ERROR", "EVENT_SEQUENCE_ERROR",
                            {"nodeid": nodeid, "detail": "duplicate phase report"})
        setup = phases["setup"]
        call = phases.get("call")
        if setup["outcome"] == "passed" and call is None:
            raise GateError("SETUP_ERROR", "EVENT_SEQUENCE_ERROR",
                            {"nodeid": nodeid, "detail": "setup passed but no call"})
        if setup["outcome"] != "passed" and call is not None:
            raise GateError("SETUP_ERROR", "EVENT_SEQUENCE_ERROR",
                            {"nodeid": nodeid, "detail": "call present without setup passed"})
        outcomes = [r["outcome"] for r in reps]
        if any(o == "failed" for o in outcomes):
            merged = "failed"
        elif setup["outcome"] == "skipped" or (call and call["outcome"] == "skipped"):
            merged = "skipped"
        elif call and call["outcome"] == "passed":
            merged = "passed"
        else:
            raise GateError("SETUP_ERROR", "EVENT_SEQUENCE_ERROR",
                            {"nodeid": nodeid, "detail": f"unmergeable {outcomes}"})
        out[(nodeid, ri)] = {
            "outcome": merged,
            "wasxfail": any(r.get("wasxfail") for r in reps),
            "phases": {r["when"]: r["outcome"] for r in reps},
        }
    return out


def junit_addr(nodeid: str) -> tuple[str, str]:
    base, bracket, params = nodeid.partition("[")
    suffix = bracket + params if bracket else ""
    parts = base.split("::")
    file_part = parts[0].replace("/", ".").replace("\\", ".")
    if file_part.endswith(".py"):
        file_part = file_part[:-3]
    classname = ".".join([file_part] + parts[1:-1])
    name = parts[-1] + suffix
    return classname, name


_SKIP, _FAIL, _ERR = "skipped", "failure", "error"


def project_junit(merged: dict) -> Counter:
    """Project merged instances to expected JUnit testcases per the supported
    sequence projection table (bound to pinned pytest version)."""
    counter = Counter()
    for (nodeid, ri), info in merged.items():
        ph = info["phases"]
        s, c, t = ph["setup"], ph.get("call"), ph["teardown"]
        xfail = info["wasxfail"]
        skip_node = (_SKIP, "pytest.xfail" if xfail else "pytest.skip")
        cases = None
        if s == "passed":
            if c == "passed":
                cases = [[]] if t == "passed" else [[(_ERR, None)]]
            elif c == "failed":
                cases = [[(_FAIL, None)]] if t == "passed" else [[(_FAIL, None)], [(_ERR, None)]]
            elif c == "skipped":
                cases = [[skip_node]] if t == "passed" else [[skip_node, (_ERR, None)]]
        elif s == "failed":
            cases = [[(_ERR, None)]] if t == "passed" else [[(_ERR, None), (_ERR, None)]]
        elif s == "skipped":
            cases = [[skip_node]] if t == "passed" else [[skip_node, (_ERR, None)]]
        if cases is None:
            raise GateError("SETUP_ERROR", "EVENT_SEQUENCE_ERROR",
                            {"nodeid": nodeid, "phases": ph})
        cn, nm = junit_addr(nodeid)
        for nodes in cases:
            counter[(cn, nm, tuple(nodes))] += 1
    return counter


def parse_junit(raw: bytes) -> Counter:
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as e:
        raise GateError("SETUP_ERROR", f"junit unparsable: {e}")
    counter = Counter()
    for tc in root.iter("testcase"):
        cn = tc.get("classname", "")
        nm = tc.get("name", "")
        nodes = []
        for child in tc:
            if child.tag in (_SKIP, _FAIL, _ERR):
                if child.tag == _SKIP:
                    nodes.append((_SKIP, child.get("type") or "pytest.skip"))
                else:
                    nodes.append((child.tag, None))
        counter[(cn, nm, tuple(nodes))] += 1
    return counter


# ------------------------------------------------------- plugin classification

def _norm_path(p: str) -> str:
    return os.path.normcase(p).replace("\\", "/")


def classify_plugins(loaded: list[dict], conftest_path: str,
                     builtin_roots: list[str]) -> tuple[list[dict], list[str]]:
    """Gate-side classification by actual registration object & module origin.
    builtin iff the module file lives under one of the pinned pytest package
    roots (probed from the bound interpreter) — a path fragment like
    `/_pytest/` elsewhere does NOT qualify. Returns (classified, errors);
    unclassifiable entries are rejected."""
    classified = []
    errors = []
    conftest_norm = _norm_path(conftest_path)
    roots = [_norm_path(r).rstrip("/") + "/" for r in builtin_roots if r]
    for rec in loaded:
        path = _norm_path(rec.get("module_path") or "")
        name = rec.get("name", "")
        cat = None
        if path == conftest_norm:
            cat = "conftest_injected"
        elif path.endswith("/conftest.py"):
            cat = "conftest_other"
        elif path and any(path.startswith(root) for root in roots):
            cat = "builtin"
        elif path:
            cat = "third_party"
        if cat is None:
            errors.append(f"unclassifiable plugin: {name} ({path})")
            cat = "unclassifiable"
        classified.append({**rec, "category": cat})
    return classified, errors


# ------------------------------------------------------------- backend policy

def eval_backend_policy(events: list[dict], merged: dict, policy: dict) -> list[dict]:
    """Backend policy evaluation over ALL session events (collection import-time
    calls included; nodeid=None follows the default tier).

    - builtin hit outside a builtin-declared override -> FALLBACK_VIOLATION;
    - bridge failure under forbid_undeclared_fallback -> BRIDGE_FAILED
      (covers a lone failed bridge with no builtin fallback);
    - iztro hit under a builtin-declared override -> BACKEND_MISMATCH
      (declared determinism broken, symmetric);
    - require_expected_hit_for_overrides: every executed *instance* of an
      override nodeid must record >=1 expected hit in its own run_index —
      hits of a sibling instance cannot be borrowed.
    """
    violations = []
    overrides = {o["nodeid"]: o["expected_backend"] for o in policy.get("overrides", [])}
    require_hit = policy.get("require_expected_hit_for_overrides", False)
    default = policy.get("default", "forbid_undeclared_fallback")
    calls = [e for e in events if e.get("type") == "backend_call"]
    for e in calls:
        nid = e.get("nodeid")
        used = e.get("backend_used")
        status = e.get("bridge_status")
        if status == "failed" and default == "forbid_undeclared_fallback":
            violations.append({"kind": "BRIDGE_FAILED", "nodeid": nid, "op": e.get("op")})
        if used == "builtin" and overrides.get(nid) != "builtin":
            violations.append({"kind": "FALLBACK_VIOLATION", "nodeid": nid, "op": e.get("op")})
        if used == "iztro" and overrides.get(nid) == "builtin":
            violations.append({"kind": "BACKEND_MISMATCH", "nodeid": nid,
                               "op": e.get("op"), "expected": "builtin"})
    if require_hit:
        hits = {}
        for e in calls:
            nid = e.get("nodeid")
            if nid in overrides and e.get("backend_used") == overrides[nid]:
                key = (nid, e.get("run_index"))
                hits[key] = hits.get(key, 0) + 1
        for (nid, ri) in merged:
            if nid in overrides and not hits.get((nid, ri)):
                violations.append({"kind": "backend_not_exercised", "nodeid": nid,
                                   "run_index": ri, "expected": overrides[nid]})
    return violations


# -------------------------------------------------------------- orchestration

def _now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _write_refusal(ev_root: Path | None, profile_id: str, code: str,
                   message: str, detail: dict) -> str | None:
    if ev_root is None:
        return None
    try:
        d = ev_root / "refusals"
        d.mkdir(parents=True, exist_ok=True)
        p = d / f"{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}-{secrets.token_hex(3)}.json"
        atomic_write(p, canonical({"kind": "refusal", "profile_id": profile_id,
                                   "code": code, "message": message,
                                   "detail": detail, "created_at": _now_iso()}))
        return str(p)
    except Exception:
        return None


def execute_gate(profile_path, expect_head: str | None,
                 attest_no_writer: bool = False) -> dict:
    started = time.time()
    ev_root = None
    profile_id = "unknown"
    lock = None
    try:
        profile = json.loads(Path(profile_path).read_text(encoding="utf-8"))
        profile_id = profile.get("profile_id", "unknown")
        paths = validate_paths(profile["paths"])
        repo, ev_root, sc_root = paths["repo"], paths["evidence"], paths["scratch"]
        phase = profile.get("phase", "candidate")
        formal = phase == "formal"
        kind = profile.get("kind", "pytest")
        profile_sha = sha256_bytes(canonical(profile))

        interp = profile["interpreter"]
        ipath = resolve(interp["path"])
        if not ipath.is_file():
            raise GateError("REFUSED:BINDING", f"interpreter missing: {ipath}")
        if sha256_file(ipath) != interp["exe_sha256"]:
            raise GateError("REFUSED:BINDING", f"interpreter sha256 mismatch: {ipath}")

        # toolchain identity before any lock, snapshot or subprocess
        validate_toolchain(profile)
        validate_formal_profile(profile)

        common_dir = _git_common_dir(repo)
        if expect_head is None:
            raise GateError("REFUSED:BINDING", "expected_head is required at run time")
        oid = expect_head.lower()
        if not re.fullmatch(r"[0-9a-f]{40}", oid):
            raise GateError("REFUSED:BINDING", f"expected_head not 40-hex: {expect_head!r}")
        if git(repo, "cat-file", "-t", oid, check=False).strip() != b"commit":
            raise GateError("REFUSED:BINDING", f"expected_head is not a commit: {oid}")
        if git_text(repo, "rev-parse", "HEAD") != oid:
            raise GateError("REFUSED:BINDING",
                            f"expected_head {oid} != repo HEAD {git_text(repo, 'rev-parse', 'HEAD')}")
        dsc = profile.get("data_source_commit")
        dsc_oid = dsc.get("value") if isinstance(dsc, dict) else dsc
        if isinstance(dsc, dict) and "equals" in dsc:
            if dsc["equals"] != "expected_head":
                raise GateError("REFUSED:COMMIT_DATA_MISMATCH",
                                f"unsupported data_source_commit reference: {dsc}")
        elif dsc_oid is not None and str(dsc_oid).lower() != oid:
            raise GateError("REFUSED:COMMIT_DATA_MISMATCH",
                            f"data_source_commit {dsc_oid} != tested commit {oid} "
                            "(overlay not implemented in this phase)")

        lock = acquire_lock(common_dir)
        try:
            result = _run_body(profile, profile_sha, phase, formal, kind,
                               repo, ev_root, sc_root, ipath, oid,
                               attest_no_writer, started)
            return result
        finally:
            if lock is not None:
                lock.unlink(missing_ok=True)
    except GateError as e:
        refusal = _write_refusal(ev_root, profile_id, e.code, str(e), e.detail)
        return {"exit_code": 7 if e.code.startswith("REFUSED") else 8,
                "receipt": None, "instance_dir": None,
                "error": {"code": e.code, "message": str(e), "detail": e.detail},
                "refusal_record": refusal}


def _run_body(profile, profile_sha, phase, formal, kind,
              repo, ev_root, sc_root, ipath, oid, attest_no_writer, started):
    f0 = capture_forensics(repo)
    untracked = untracked_paths(f0["porcelain_bytes"])
    allowed = set(profile.get("allowed_untracked", []))
    extra = [p for p in untracked if p not in allowed]
    if extra or f0["diff_bytes"]:
        raise GateError("REFUSED:DIRTY_START", "workspace not clean at start",
                        {"untracked_not_allowed": extra,
                         "tracked_dirty": bool(f0["diff_bytes"])})

    ext_entries = profile.get("external_inputs", [])
    captured = {}
    if ext_entries:
        if not attest_no_writer:
            raise GateError("REFUSED:ATTESTATION_REQUIRED",
                            "external inputs present; --attest-no-writer required")
        interval = float(profile.get("capture_interval_s", 60))
        captured = capture_external_inputs(repo, ext_entries, interval)

    # member list + expected collection: single read, SHA-verified, consumed
    # from the same bytes; bindings enter the artifact chain
    consumed_paths, member_binding = load_member_list(profile)
    expected_counter, collection_binding = load_expected_collection(profile, oid)

    run_id = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + "-" + secrets.token_hex(4)
    instance_dir = ev_root / profile["profile_id"] / run_id
    instance_dir.parent.mkdir(parents=True, exist_ok=True)
    os.mkdir(instance_dir)
    ensure_under(instance_dir, ev_root, "instance_dir")
    snap_base = sc_root / run_id
    snap_base.mkdir(parents=True)
    snap = snap_base / "snap"
    ensure_under(snap, sc_root, "snapshot_dir")

    varmap = {"{python}": str(ipath), "{instance_dir}": str(instance_dir),
              "{run_instance_id}": run_id, "{scratch_root}": str(sc_root)}
    env_spec = profile.get("env", {})
    if env_spec.get("construction") != "empty_whitelist":
        raise GateError("SETUP_ERROR", "env.construction must be empty_whitelist")
    env = {k: substitute(v, varmap) for k, v in env_spec["vars"].items()}
    for k in ("TEMP", "TMP"):
        if k in env:
            Path(env[k]).mkdir(parents=True, exist_ok=True)
    intended_env_fp = env_fingerprint(env)
    argv = resolve_argv(profile["argv_template"], varmap)
    watchdog_s = int(profile.get("watchdog_seconds", 7200))

    inputs_fp = sha256_bytes(canonical(list(consumed_paths)))
    state_fingerprint = sha256_bytes(
        f"{f0['head_oid']}:{sha256_bytes(f0['porcelain_bytes'])}:"
        f"{sha256_bytes(f0['diff_bytes'])}:{inputs_fp}".encode())[:16]

    start_man = {
        "kind": "start", "schema_version": SCHEMA_VERSION, "gate": GATE_NAME,
        "profile_id": profile["profile_id"], "profile_sha256": profile_sha,
        "phase": phase, "run_instance_id": run_id, "created_at": _now_iso(),
        "expected_head": oid, "data_source_commit": oid,
        "state_fingerprint": state_fingerprint,
        "forensics": {
            "head_oid": f0["head_oid"],
            "status_porcelain_z_b64": base64.b64encode(f0["porcelain_bytes"]).decode(),
            "status_porcelain_z_sha256": sha256_bytes(f0["porcelain_bytes"]),
            "tracked_diff_sha256": sha256_bytes(f0["diff_bytes"]),
            "refs_sha256": sha256_bytes(f0["refs_bytes"])},
        "untracked_set": untracked, "allowed_untracked": sorted(allowed),
        "env": env, "env_fingerprint": intended_env_fp, "argv": argv,
        "attestations": {"premise_no_concurrent_writer": bool(attest_no_writer)},
        "external_inputs": {eid: {"states": c["states"], "t0_t1_consistent": True}
                            for eid, c in captured.items()},
        "bindings": {"member_list": member_binding,
                     "expected_collection": collection_binding},
        "paths": {"repo_root": str(repo), "evidence_root": str(ev_root),
                  "scratch_root": str(sc_root)},
    }
    start_sha = write_manifest(instance_dir, "start.manifest.json", start_man)

    create_snapshot(repo, snap, oid, instance_dir / "no-hooks")
    if (snap / "conftest.py").exists():
        raise GateError("REFUSED:SNAPSHOT_HAS_ROOT_CONFTEST",
                        "tested commit tree already has root conftest.py; refusing to overwrite")
    fingerprint = verify_snapshot_bytes(snap)
    for eid, cap in captured.items():
        entry = cap["entry"]
        for sfx, data in cap["bytes"].items():
            rel = entry["snapshot_path"] + sfx
            dst = snap / rel
            if data is None:
                fingerprint[rel] = fingerprint.get(rel)
                if fingerprint[rel] is not None or dst.exists():
                    raise GateError("REFUSED:INPUT_IDENTITY_MISMATCH",
                                    f"unexpected file in snapshot: {rel}")
                fingerprint.pop(rel, None)
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(data)
            if sha256_file(dst) != sha256_bytes(data):
                raise GateError("SETUP_ERROR", f"external copy re-verify failed: {rel}")
            fingerprint[rel] = sha256_bytes(data)

    missing_members = [m for m in consumed_paths if m not in fingerprint]
    if missing_members:
        raise GateError("REFUSED:BINDING",
                        "member paths not present in tested commit tree",
                        {"missing": missing_members[:10], "count": len(missing_members)})

    events_path = instance_dir / "events.jsonl"
    gate_files = {}
    if kind == "pytest" and profile.get("inject_conftest", True):
        plugin_src = _PLUGIN_SOURCE_PATH.read_text(encoding="utf-8")
        if "__GATE_EVENTS_PATH__" not in plugin_src:
            raise GateError("SETUP_ERROR", "gate plugin source missing placeholder")
        content = plugin_src.replace("__GATE_EVENTS_PATH__", events_path.as_posix())
        (snap / "conftest.py").write_bytes(content.encode("utf-8"))
        gate_files["conftest.py"] = sha256_bytes(content.encode("utf-8"))

    probe_rec = probe_runtime(str(ipath), snap, env)
    snap_man = {
        "kind": "snapshot", "snapshot_dir": str(snap), "expected_head": oid,
        "nohooks_dir": str(instance_dir / "no-hooks"),
        "file_count": len(fingerprint), "tree_fingerprint": fingerprint,
        "external_copies": sorted(
            entry["snapshot_path"] + sfx
            for entry in (c["entry"] for c in captured.values())
            for sfx in ["", *(sc2["suffix"] for sc2 in entry.get("sidecars", []))]),
        "gate_files": gate_files, "probe_runtime_record": probe_rec,
        "start_sha256": start_sha,
    }
    snapshot_sha = write_manifest(instance_dir, "snapshot.manifest.json", snap_man)

    poll_spec = profile.get("poll", {})
    max_bytes = int(poll_spec.get("max_file_bytes", 50 * 1024 * 1024))
    poll_targets = []
    for rel in consumed_paths:
        p = snap / rel
        if p.is_file() and p.stat().st_size <= max_bytes:
            poll_targets.append((f"snapshot:{rel}",
                                 (lambda p=p: p.read_bytes() if p.exists() else None)))
    poll_targets.append(("refs", lambda: git(repo, "show-ref", "--head", "-d")))
    poll_targets.append(("interpreter", lambda: ipath.read_bytes()))
    poller = Poller(poll_targets, float(poll_spec.get("interval_s", 30)))
    poller.start()

    collection_sha = None
    cres = None
    try:
        if kind == "pytest":
            cres = run_process(collection_argv(argv), snap, env, watchdog_s,
                               instance_dir, "collection")
            collection_sha = write_manifest(
                instance_dir, "collection.artifact.json",
                {"kind": "collection", "result": cres, "snapshot_sha256": snapshot_sha})
        # run.manifest is the pre-execution intent declaration and MUST be
        # written before the wrapped command starts; execution results are
        # recorded in post.manifest, not here.
        run_sha = write_manifest(
            instance_dir, "run.manifest.json",
            {"kind": "run", "argv": argv,
             "junit_expected": str(instance_dir / "junit.xml"),
             "collection_sha256": collection_sha})
        rres = run_process(argv, snap, env, watchdog_s, instance_dir, "run")
    finally:
        poller.stop()
        poller.join(timeout=10)

    result = _analyze_and_publish(
        profile, profile_sha, phase, formal, kind, repo, snap, instance_dir,
        f0, fingerprint, gate_files, events_path, probe_rec, cres if kind == "pytest" else None,
        rres, poller, intended_env_fp, state_fingerprint, run_id, oid,
        start_sha, snapshot_sha, collection_sha, run_sha, attest_no_writer, started,
        expected_counter)
    result["instance_dir"] = str(instance_dir)
    return result


# ------------------------------------------------------ analysis & publishing

def _analyze_and_publish(profile, profile_sha, phase, formal, kind, repo, snap,
                         instance_dir, f0, fingerprint, gate_files, events_path,
                         probe_rec, cres, rres, poller, intended_env_fp,
                         state_fingerprint, run_id, oid,
                         start_sha, snapshot_sha, collection_sha, run_sha,
                         attest_no_writer, started, expected_counter=None):
    verdict_items = []

    def item(name, ok, detail=None):
        verdict_items.append({"name": name, "ok": bool(ok), "detail": detail})

    # ---- single-read JUnit
    junit_status = "missing"
    junit_counter = None
    junit_sha = None
    junit_path = instance_dir / "junit.xml"
    if junit_path.exists():
        jb = junit_path.read_bytes()
        junit_sha = sha256_bytes(jb)
        if not jb.strip():
            junit_status = "empty"
        else:
            try:
                junit_counter = parse_junit(jb)
                junit_status = "ok"
            except Exception:
                junit_status = "unparsable"

    # ---- single-read events
    events_status = "missing"
    events = []
    events_raw = b""
    if events_path.exists():
        events_raw = events_path.read_bytes()
        if events_raw.strip():
            events, truncated = parse_events(events_raw)
            events_status = "partial" if truncated else ("ok" if events else "empty")
        else:
            events_status = "empty"
    events_sha = sha256_bytes(events_raw) if events_raw else None

    sessions = split_sessions(events)
    run_session = sessions[-1] if sessions else []
    coll_session = sessions[-2] if len(sessions) >= 2 else []
    rt_records = [s[0] for s in sessions if s and s[0].get("type") == "runtime_record"]

    merged = {}
    analysis_ok = True
    backend_violations = []
    if kind == "pytest":
        # collection equality (multiset, collection vs executed; both sessions' collections equal)
        reports = [e for e in run_session if e.get("type") == "report"]
        groups = group_instances(reports)
        merged = validate_and_merge(groups)
        executed_counter = Counter()
        for (nid, _ri) in merged:
            executed_counter[nid] += 1
        coll_nodeids = next((e["nodeids"] for e in coll_session if e.get("type") == "collection"), None)
        run_coll = next((e["nodeids"] for e in run_session if e.get("type") == "collection"), None)
        collect_errors = [e for e in events if e.get("type") == "collect_report"]
        coll_ok = (coll_nodeids is not None and run_coll is not None
                   and Counter(coll_nodeids) == executed_counter == Counter(run_coll)
                   and not collect_errors)
        item("collection_equal", coll_ok,
             {"collected": sum(Counter(coll_nodeids or []).values()),
              "executed": sum(executed_counter.values()),
              "collect_errors": len(collect_errors)})
        analysis_ok &= coll_ok

        # expected collection binding: pinned nodeid multiset vs this run's
        # actual collection (multiplicity preserved by Counter)
        if expected_counter is not None:
            exp_ok = coll_nodeids is not None and Counter(coll_nodeids) == expected_counter
            item("expected_collection_match", exp_ok,
                 None if exp_ok else {
                     "expected_only": sorted((expected_counter - Counter(coll_nodeids or [])).elements())[:10],
                     "actual_only": sorted((Counter(coll_nodeids or []) - expected_counter).elements())[:10]})
            analysis_ok &= exp_ok

        # JUnit projection cross-check
        if junit_status == "ok":
            projected = project_junit(merged)
            mapping_ok = projected == junit_counter
            if not mapping_ok:
                missing = projected - junit_counter
                extra = junit_counter - projected
                item("junit_mapping", False,
                     {"projected_minus_actual": [list(k) for k in missing],
                      "actual_minus_projected": [list(k) for k in extra]})
            else:
                item("junit_mapping", True)
            analysis_ok &= mapping_ok
        else:
            item("junit_mapping", False, {"junit_status": junit_status})
            analysis_ok = False

        # runtime three-way (probe/collection/run; common identity fields only)
        cmp_fields = ["sys_executable", "exe_sha256", "python_version",
                      "env_fingerprint", "pytest_version"]
        rt_ok = True
        for rec in rt_records + [probe_rec]:
            for f in cmp_fields:
                if rec.get(f) != probe_rec.get(f):
                    rt_ok = False
        for rec in rt_records:
            if rec.get("env_fingerprint") != intended_env_fp:
                rt_ok = False
        item("runtime_consistent", rt_ok)
        analysis_ok &= rt_ok

        # backend three-way: probe vs collection vs run on common fields
        _BACKEND_CMP = ("importable", "backend_python", "iztro_available",
                        "iztro_version", "bridge_module_sha256", "backend_exe_sha256")
        back_ok = True
        probe_backend = (probe_rec.get("backend_resolution") or {}).get("lunar_calendar", {})
        for rec in rt_records:
            rec_backend = (rec.get("backend_resolution") or {}).get("lunar_calendar", {})
            for f in _BACKEND_CMP:
                if rec_backend.get(f) != probe_backend.get(f):
                    back_ok = False
        item("backend_resolution_consistent", back_ok)
        analysis_ok &= back_ok

        # pinned pytest version (profile pin vs every observed runtime)
        pv_spec = profile.get("pytest_version")
        pv_val = pv_spec.get("value") if isinstance(pv_spec, dict) else pv_spec
        pv_ok = True
        if pv_val:
            for rec in rt_records + [probe_rec]:
                if rec.get("pytest_version") != pv_val:
                    pv_ok = False
        item("pytest_version_pinned", pv_ok,
             None if pv_ok else {"want": pv_val})
        analysis_ok &= pv_ok

        # pinned interpreter version (runtime records vs profile expectation)
        iv = (profile.get("interpreter") or {}).get("version")
        iv_ok = True
        if iv:
            for rec in rt_records + [probe_rec]:
                if rec.get("python_version") != iv:
                    iv_ok = False
        item("interpreter_version_pinned", iv_ok, None if iv_ok else {"want": iv})
        analysis_ok &= iv_ok

        # interpreter/backend allow-list: PAIRWISE (path, sha256) membership —
        # a matching sha with a different path (or vice versa) is not allowed.
        allow = profile.get("backend_policy", {}).get("allowed_interpreters", [])
        allow_ok = True
        if allow:
            allowed_pairs = {(_norm_path(e.get("path", "")), e.get("exe_sha256"))
                             for e in allow}

            def _member(path, sha):
                return (_norm_path(path or ""), sha) in allowed_pairs

            for rec in rt_records + [probe_rec]:
                if not _member(rec.get("sys_executable"), rec.get("exe_sha256")):
                    allow_ok = False
                be = ((rec.get("backend_resolution") or {})
                      .get("lunar_calendar", {}))
                bp = be.get("backend_python")
                if bp is not None and not _member(bp, be.get("backend_exe_sha256")):
                    allow_ok = False
        item("backend_allowlist", allow_ok)
        analysis_ok &= allow_ok

        # pinned backend self-report expectations (version/bridge module hash)
        bsr = profile.get("backend_policy", {}).get("backend_self_report")
        bsr_ok = True
        if bsr:
            # profile key -> runtime record key (profile uses "version",
            # runtime self-report records "iztro_version")
            pairs = [("version", "iztro_version"),
                     ("bridge_module_sha256", "bridge_module_sha256")]
            for rec in rt_records + [probe_rec]:
                be = ((rec.get("backend_resolution") or {})
                      .get("lunar_calendar", {}))
                if not be.get("backend_python"):
                    bsr_ok = False  # pinned backend must actually resolve
                for pk, rk in pairs:
                    v = bsr.get(pk)
                    if v is not None and be.get(rk) != v:
                        bsr_ok = False
        item("backend_self_report", bsr_ok)
        analysis_ok &= bsr_ok

        # plugin evidence
        builtin_roots = [probe_rec.get("pytest_pkg_dir"), probe_rec.get("_pytest_pkg_dir")]
        plugin_ok = True
        for rec in rt_records:
            gp = rec.get("gate_plugin", {})
            if not gp.get("loaded") or gp.get("sha256") != gate_files.get("conftest.py"):
                plugin_ok = False
            if not rec.get("timeout_option_registered"):
                raise GateError("SETUP_ERROR", "pytest --timeout option not registered")
            classified, errs = classify_plugins(
                rec.get("loaded_plugins", []),
                str((snap / "conftest.py").resolve()),
                builtin_roots)
            if errs:
                plugin_ok = False
            third = [c for c in classified if c["category"] == "third_party"]
            if {c["name"] for c in third} != {"pytest_timeout"}:
                plugin_ok = False
            injected = [c for c in classified if c["category"] == "conftest_injected"]
            other = [c for c in classified if c["category"] == "conftest_other"]
            if len(injected) != 1 or other:
                plugin_ok = False
        item("plugin_evidence", plugin_ok)
        analysis_ok &= plugin_ok

        # backend policy (all session events: import-time calls included)
        backend_violations = eval_backend_policy(
            events, merged, profile.get("backend_policy", {}))
        item("backend_policy", not backend_violations, backend_violations)
        analysis_ok &= not backend_violations

    # ---- original-repo endpoint drift
    f1 = capture_forensics(repo)
    item("head_equal", f1["head_oid"] == f0["head_oid"],
         {"pre": f0["head_oid"], "post": f1["head_oid"]})
    item("status_equal", f1["porcelain_bytes"] == f0["porcelain_bytes"])
    item("tracked_diff_equal", f1["diff_bytes"] == f0["diff_bytes"])
    item("refs_equal", f1["refs_bytes"] == f0["refs_bytes"])
    endpoint_ok = all(v["ok"] for v in verdict_items
                      if v["name"].endswith("_equal") and v["name"] != "collection_equal")

    # ---- snapshot rescan
    rescan_violations = rescan_snapshot(snap, fingerprint, gate_files)
    item("snapshot_rescan", not rescan_violations, rescan_violations[:20])

    # ---- poll (diagnostic; violation = positive evidence -> invalid)
    item("poll_no_violation", not poller.violations,
         {"polls": poller.polls, "violations": poller.violations[:10]})

    # ---- outcome taxonomy
    rc = rres["rc"]
    if rres["watchdog_fired"] or rc is None:
        outcome = "timeout"
    elif kind == "command":
        outcome = "completed"
    elif rc not in PYTEST_KNOWN_RCS:
        outcome = "abnormal_exit"
    else:
        proof = (junit_status == "ok" and events_status == "ok"
                 and any(e.get("type") == "session_finish" for e in run_session))
        if not proof:
            outcome = "incomplete"
        elif rc == 2:
            outcome = "interrupted"
        elif rc == 3:
            outcome = "internal_error"
        elif rc == 4:
            outcome = "usage_error"
        elif rc == 5:
            outcome = "no_tests"
        else:
            outcome = "completed"
    item("outcome_completed", outcome == "completed", {"outcome": outcome, "rc": rc})

    gate_valid = (endpoint_ok and not rescan_violations
                  and not poller.violations and analysis_ok)
    authoritative, evidence_level = compute_flags(
        phase, profile["profile_id"], gate_valid, outcome, rc)

    if outcome in ("timeout", "terminated", "abnormal_exit", "incomplete"):
        exit_code = 5
    elif not gate_valid:
        exit_code = 6
    elif outcome == "completed" and rc == 0:
        exit_code = 0
    else:
        exit_code = 4

    post_man = {
        "kind": "post", "run_sha256": run_sha,
        "run_result": rres,
        "events_sha256": events_sha,
        "junit_sha256": junit_sha,
        "forensics_post": {
            "head_oid": f1["head_oid"],
            "status_porcelain_z_sha256": sha256_bytes(f1["porcelain_bytes"]),
            "tracked_diff_sha256": sha256_bytes(f1["diff_bytes"]),
            "refs_sha256": sha256_bytes(f1["refs_bytes"])},
        "poll": {"interval_s": poller.interval, "polls": poller.polls,
                 "violations": poller.violations, "role": "diagnostic_only"},
        "rescan_violations": rescan_violations,
        "junit_status": junit_status, "events_status": events_status,
        "outcome": outcome, "rc": rc, "cleanup_result": rres["cleanup_result"],
        "duration_s": round(time.time() - started, 3),
    }
    post_sha = write_manifest(instance_dir, "post.manifest.json", post_man)

    receipt = {
        "schema_version": SCHEMA_VERSION, "gate": GATE_NAME,
        "profile_id": profile["profile_id"], "profile_sha256": profile_sha,
        "phase": phase, "kind": kind,
        "run_instance_id": run_id, "state_fingerprint": state_fingerprint,
        "expected_head": oid, "data_source_commit": oid,
        "created_at": _now_iso(),
        "artifacts": {"start_sha256": start_sha, "snapshot_sha256": snapshot_sha,
                      "collection_sha256": collection_sha, "run_sha256": run_sha,
                      "post_sha256": post_sha},
        "outcome": outcome, "rc": rc, "junit_status": junit_status,
        "events_status": events_status, "cleanup_result": rres["cleanup_result"],
        "verdict": {"gate_valid": gate_valid, "items": verdict_items},
        "authoritative_merge_gate": authoritative,
        "evidence_level": evidence_level,
        "junit": ({"sha256": junit_sha,
                   "testcases": sum(junit_counter.values()) if junit_counter else 0}
                  if junit_sha else None),
        "events": ({"sha256": events_sha, "records": len(events)}
                   if events_sha else None),
        "attestations": {"premise_no_concurrent_writer": bool(attest_no_writer)},
        "backend_violations": backend_violations,
        "coverage_note": COVERAGE_NOTE,
    }
    receipt_sha = sha256_bytes(canonical(receipt))
    atomic_write(instance_dir / "receipt.json", canonical(receipt))

    return {"exit_code": exit_code, "receipt": receipt,
            "receipt_sha256": receipt_sha, "outcome": outcome,
            "gate_valid": gate_valid, "evidence_level": evidence_level}


# ----------------------------------------------------------------------- CLI

def main(argv=None) -> int:
    import argparse
    p = argparse.ArgumentParser(description="clean-workspace gate")
    p.add_argument("--profile", required=True)
    p.add_argument("--expect-head", default=None)
    p.add_argument("--attest-no-writer", action="store_true")
    args = p.parse_args(argv)
    r = execute_gate(args.profile, args.expect_head, args.attest_no_writer)
    summary = {"exit_code": r["exit_code"], "instance_dir": r.get("instance_dir"),
               "outcome": r.get("outcome"), "gate_valid": r.get("gate_valid"),
               "evidence_level": r.get("evidence_level"),
               "error": r.get("error"), "refusal_record": r.get("refusal_record")}
    if r.get("receipt"):
        summary["authoritative_merge_gate"] = r["receipt"]["authoritative_merge_gate"]
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return r["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
