"""Check readiness against verified ledger fields; no product acceptance claim.

Full-suite identity is explicitly pinned in fullsuite-baseline.json. --write
preserves original bytes; evidence SHA updates require separate registration.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
ACC = ROOT / "docs" / "acceptance" / "software-delivery" / "r13-2026-10-22"
DOC = ACC / "final-acceptance-readiness.md"
STATUS = ACC / "status.md"
_STATUS_HEADING = "## 当前口径"
_HAND_NUMBER_PATTERNS = (
    (re.compile(r"\*\*\d+"), "手写的粗体现状数字"),
    (re.compile(r"水位线\s*\*{0,2}\d"), "手写的水位线"),
    (re.compile(r"(?:九|十|十一|十二|十三)门\s*(?:PASS|通过)"), "手写的门禁通过数"),
    (re.compile(r"\d+\s*claims"), "手写的 claim 数"),
)

_DOC_CLAIM_PATTERNS = (
    (re.compile(r"evidence-index\.json\s*[（(]?\s*(\d+)\s*条"), "entries", "evidence-index.json 条目数"),
)

BLOCK_START = "<!-- acceptance-state:start -->"
BLOCK_END = "<!-- acceptance-state:end -->"
KEYS = ("entries", "residues_total", "residues_open", "links_checked", "delivery_build",
        "delivery_payload_sha256", "latest_fullsuite_evidence", "latest_fullsuite_numbers")
COUNTS = ("passed", "failed", "skipped", "deselected", "xfailed", "errors")
SOURCE_NAMES = ("evidence-index.json", "evidence-index-watermark.json", "residue-registry.json",
                "release-manifest.json", "adjudication-index.md", "fullsuite-baseline.json")


def _load_checker():
    spec = importlib.util.spec_from_file_location("ledger_checker", ROOT / "scripts/check_ledger_consistency.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _json(path):
    return json.loads(path.read_bytes())


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _bound(artifact):
    path = (ROOT / artifact["path"]).resolve()
    if not path.is_relative_to(ROOT.resolve()) or not re.fullmatch(r"[a-f0-9]{64}", artifact["sha256"]):
        raise ValueError("Invalid bound artifact identity")
    raw = path.read_bytes()
    if _sha(raw) != artifact["sha256"] or ("bytes" in artifact and len(raw) != artifact["bytes"]):
        raise ValueError(f"Bound artifact identity mismatch: {path.name}")
    return raw


def _registered(entry, artifact):
    artifacts = list(entry.get("artifacts") or [])
    if isinstance(entry.get("artifact"), dict):
        artifacts.append(entry["artifact"])
    return any(a.get("path") == artifact["path"] and a.get("sha256") == artifact["sha256"]
               for a in artifacts)


def _run_counts(by_id):
    pointer = _json(ACC / "fullsuite-baseline.json")
    if (pointer.get("schema_version") != 1 or pointer.get("scope") != "repository_non_e2e"
            or pointer.get("execution_status") != "completed"):
        raise ValueError("Baseline must explicitly identify a completed non-e2e run")
    eid = pointer["evidence_id"]
    entry = by_id[eid]
    if entry.get("status", "completed") not in ("completed", "recorded") or entry.get("withdrawn"):
        raise ValueError("Baseline evidence is not an active completed record")
    artifact = pointer["receipt"]
    if not _registered(entry, artifact):
        raise ValueError("Baseline receipt is not registered under its evidence id")
    receipt = json.loads(_bound(artifact))
    if receipt.get("id") != eid or receipt.get("status", "completed") != "completed":
        raise ValueError("Baseline receipt identity/status mismatch")
    command = receipt.get("command", "")
    if (not isinstance(command, str) or not re.search(r"-m\s+pytest\s+tests[/\\](?:\s|$)", command)
            or "not e2e" not in command):
        raise ValueError("Receipt does not describe the repository non-e2e full-suite command")
    tokens = shlex.split(command)
    position = next((i for i in range(len(tokens) - 2) if tokens[i:i+2] == ["-m", "pytest"]), None)
    if position is None or tokens[position + 2] not in ("tests/", "tests\\"):
        raise ValueError("Invalid full-suite command target")
    prefix = tokens[:position]
    while prefix and re.fullmatch(r"(?:PATH|TMPDIR)=[^\r\n;|&]+", prefix[0]):
        prefix.pop(0)
    if len(prefix) != 1 or not re.fullmatch(r"(?:[^\r\n;|&]+[/\\])?python(?:3(?:\.\d+)?)?(?:\.exe)?", prefix[0]):
        raise ValueError("Full-suite command must directly invoke a Python interpreter")
    options = tokens[position + 3:]
    selection = []
    while options:
        option = options.pop(0)
        if option in ("-m", "-p"):
            value = options.pop(0) if options else ""
            if (option, value) not in (("-m", "not e2e"), ("-p", "no:cacheprovider")):
                raise ValueError("Unsupported full-suite selection/plugin")
            if option == "-m":
                selection.append(value)
        elif option not in ("-q", "-rs", "--timeout-method=thread") and not re.fullmatch(r"--timeout=[1-9][0-9]*", option):
            raise ValueError("Unsupported full-suite option; scope must be reviewed explicitly")
    if selection != ["not e2e"]:
        raise ValueError("Full-suite selection must be exactly not e2e")
    result = receipt["result"]
    for key in (*COUNTS, "exit_code"):
        if type(result.get(key)) is not int or result[key] < 0:
            raise ValueError(f"Missing/invalid run count: {key}")
    if result["exit_code"] != (1 if result["failed"] or result["errors"] else 0):
        raise ValueError("Run exit code conflicts with result counts")
    logs = [a for a in receipt["artifacts"] if a["path"].endswith(".log")]
    if len(logs) != 1 or not _registered(entry, logs[0]):
        raise ValueError("Expected one registered raw pytest log")
    raw = _bound(logs[0])
    # Original logs mix console encodings; the terminal summary is ASCII.
    summaries = re.findall(rb"^([0-9]+ [^\r\n]+?) in [0-9.]+s(?:[^\r\n]*)\r?$", raw, re.M)
    if len(summaries) != 1:
        raise ValueError("Expected one complete terminal pytest summary")
    if not raw.rstrip(b"\r\n").rsplit(b"\n", 1)[-1].startswith(summaries[0] + b" in "):
        raise ValueError("Pytest summary is not the final output line")
    counts = dict.fromkeys(COUNTS, 0)
    seen = set()
    for token in summaries[0].decode("ascii").split(", "):
        match = re.fullmatch(r"(\d+) (passed|failed|skipped|deselected|xfailed|errors?|warnings?)", token)
        if not match:
            raise ValueError("Unknown pytest outcome in terminal summary")
        key = {"error": "errors", "warning": "warnings"}.get(match[2], match[2])
        if key in seen:
            raise ValueError("Duplicate pytest outcome in terminal summary")
        seen.add(key)
        if key in counts:
            counts[key] = int(match[1])
    if any(result[k] != counts[k] for k in COUNTS):
        raise ValueError("Structured counts conflict with bound raw log")
    if not sum(counts[k] for k in COUNTS if k != "deselected"):
        raise ValueError("Full-suite record contains no executed test outcomes")
    return eid, " / ".join(f"{counts[k]} {k}" for k in COUNTS)


def actual_state() -> dict[str, str]:
    checker = _load_checker()
    failures, info = [], {}
    by_id = checker.check_evidence_index(ACC, failures, info)
    checker.check_watermark(ACC, by_id, failures, info)
    checker.check_residues(ACC, by_id, failures, info)
    checker.check_adjudication_links(ACC, failures, info)
    if failures:
        raise ValueError("Source checks failed: " + "; ".join(failures))
    idx = _json(ACC / "evidence-index.json")
    residues = _json(ACC / "residue-registry.json")
    manifest = _json(ACC / "release-manifest.json")
    if not isinstance(idx.get("entries"), list) or not idx["entries"]:
        raise ValueError("Missing evidence entries")
    for entry in idx["entries"]:
        artifacts = list(entry.get("artifacts") or [])
        if isinstance(entry.get("artifact"), dict):
            artifacts.append(entry["artifact"])
        for artifact in artifacts:
            expected = artifact.get("sha256")
            if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected):
                raise ValueError(f"Missing/invalid artifact SHA: {entry['id']} {artifact.get('path')}")
    if not isinstance(residues.get("items"), list):
        raise ValueError("Missing residue items")
    ids = [r["id"] for r in residues["items"]]
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate residue ids")
    eid, counts = _run_counts(by_id)
    state = dict(entries=str(len(idx["entries"])), residues_total=str(len(ids)),
                 residues_open=str(sum(r["status"] == "open" for r in residues["items"])),
                 links_checked=str(info["adjudication_links"]["checked"]),
                 delivery_build=manifest["installer"]["build_id"],
                 delivery_payload_sha256=manifest["bundle"]["exe_sha256"],
                 latest_fullsuite_evidence=eid, latest_fullsuite_numbers=counts)
    _validate_state(state)
    return state


def _validate_state(state):
    if set(state) != set(KEYS) or any(not isinstance(v, str) or not v for v in state.values()):
        raise ValueError("State requires the fixed eight nonempty string fields")
    if any(not re.fullmatch(r"0|[1-9][0-9]*", state[k]) for k in KEYS[:4]):
        raise ValueError("Invalid state count")
    if int(state["residues_open"]) > int(state["residues_total"]):
        raise ValueError("Open residue count exceeds total")
    if not re.fullmatch(r"[0-9a-f]{64}", state["delivery_payload_sha256"]):
        raise ValueError("Invalid payload SHA-256")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", state["delivery_build"]):
        raise ValueError("Invalid build identity")
    if not re.fullmatch(r"e[0-9]+", state["latest_fullsuite_evidence"]):
        raise ValueError("Invalid fullsuite evidence id")
    pattern = " / ".join(r"(?:0|[1-9][0-9]*) " + k for k in COUNTS)
    if not re.fullmatch(pattern, state["latest_fullsuite_numbers"]):
        raise ValueError("Missing/invalid six-outcome fullsuite counts")


def parse_block(text: str, doc: Path | None = None) -> dict[str, str]:
    if text.count(BLOCK_START) != 1 or text.count(BLOCK_END) != 1:
        raise ValueError(f"{(doc or DOC).name}: expected exactly one acceptance-state block")
    left, right = text.index(BLOCK_START), text.index(BLOCK_END)
    if right <= left:
        raise ValueError("Reversed acceptance-state markers")
    parsed = {}
    for line in text[left + len(BLOCK_START):right].splitlines():
        if not line.strip() or line == "机器可读状态块（由 scripts/check_doc_state_claims.py 校验，勿手改数值）":
            continue
        match = re.fullmatch(r"- ([a-z0-9_]+): (.*)", line)
        if not match or match[1] in parsed:
            raise ValueError("Invalid/duplicate state field")
        parsed[match[1]] = match[2]
    _validate_state(parsed)
    return parsed


def render_block(state: dict[str, str]) -> str:
    _validate_state(state)
    return "\n".join([BLOCK_START, "机器可读状态块（由 scripts/check_doc_state_claims.py 校验，勿手改数值）",
                       *(f"- {k}: {state[k]}" for k in KEYS), BLOCK_END])


def _exclusive_write(path, raw):
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def _snapshot():
    return {name: _sha((ACC / name).read_bytes()) for name in SOURCE_NAMES}


def _write_block(doc, original, state, snapshot):
    start, end = BLOCK_START.encode(), BLOCK_END.encode()
    left, right = original.index(start), original.index(end) + len(end)
    newline = "\r\n" if b"\r\n" in original[left:right] else "\n"
    block = render_block(state).replace("\n", newline).encode("utf-8", errors="strict")
    replacement = original[:left] + block + original[right:]
    folder = doc.parent / "state-write-receipts" / uuid.uuid4().hex
    folder.mkdir(parents=True, exist_ok=False)
    _exclusive_write(folder / "before.bin", original)
    _exclusive_write(folder / "candidate.bin", replacement)
    receipt = {"status": "PREPARED", "before_sha256": _sha(original),
               "after_sha256": _sha(replacement), "sources": snapshot,
               "final_acceptance": False}
    _exclusive_write(folder / "prepared.json", json.dumps(receipt).encode("utf-8"))
    if actual_state() != state or _snapshot() != snapshot or doc.read_bytes() != original:
        raise ValueError(f"Concurrent change; originals and candidate retained at {folder}")
    os.replace(folder / "candidate.bin", doc)
    receipt["status"] = "WRITTEN_PENDING_SHA_REGISTRATION_AND_VERIFICATION"
    _exclusive_write(folder / "written.json", json.dumps(receipt).encode("utf-8"))
    failures, info = [], {}
    _load_checker().check_evidence_index(ACC, failures, info)
    print(f"WROTE_PENDING_VERIFICATION receipt={folder}")
    for failure in failures:
        print(f"[FAIL] {failure}")
    return 1 if failures else 0


def check_doc_claims(text: str, state: dict[str, str], doc: Path | None = None) -> str:
    """正文里手写的现状数字必须等于机器状态块，否则等于第二份互相漂移的真相。"""
    doc = Path(doc) if doc is not None else DOC
    checked = 0
    for pattern, key, label in _DOC_CLAIM_PATTERNS:
        for match in pattern.finditer(text):
            checked += 1
            if match.group(1) != state[key]:
                raise ValueError(
                    f"{doc.name}: {label}手写为 {match.group(1)}，机器状态为 {state[key]}")
    return f"{doc.name}: {checked} 处手写现状数字与机器状态一致"


def check_status_block(doc: Path | None = None) -> str:
    # 默认值在调用时解析：绑定到导入期的 STATUS 会让 --doc/测试替换失效（同 e418 的 root 缺陷）。
    doc = Path(doc) if doc is not None else STATUS
    lines = doc.read_text(encoding="utf-8-sig").splitlines()
    heads = [i for i, line in enumerate(lines) if line.startswith(_STATUS_HEADING)]
    if len(heads) != 1:
        raise ValueError(f"{doc.name}: 期望恰好一个 '{_STATUS_HEADING}' 小节，实得 {len(heads)}")
    start = heads[0] + 1
    end = next((i for i in range(start, len(lines)) if lines[i].startswith("## ")), len(lines))
    section = "\n".join(lines[start:end])
    for pattern, label in _HAND_NUMBER_PATTERNS:
        match = pattern.search(section)
        if match:
            raise ValueError(
                f"{doc.name}: '{_STATUS_HEADING}' 段内出现{label}（{match.group(0)!r}）；"
                "现状数字须来自 final-acceptance-readiness.md 的机器状态块")
    return f"{doc.name}: 当前口径段无手写现状数字"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--doc", default=str(DOC))
    args = parser.parse_args(argv)
    try:
        state = actual_state()
        snapshot = _snapshot()
        doc = Path(args.doc)
        original = doc.read_bytes()
        declared = parse_block(original.decode("utf-8-sig"), doc)
        claim_note = check_doc_claims(original.decode("utf-8-sig"), declared, doc)
        status_note = check_status_block()
        if args.write:
            return _write_block(doc, original, state, snapshot)
        problems = [f"{k}: document={declared[k]!r} actual={state[k]!r}"
                    for k in KEYS if declared[k] != state[k]]
        if problems:
            print("RESULT: FAIL\n" + "\n".join(problems))
            return 1
        print("RESULT: PASS (ledger/manifest fields; not independent payload or product acceptance)")
        print(claim_note)
        print(status_note)
        print("state=" + json.dumps(state, ensure_ascii=False))
        return 0
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print(f"RESULT: FAIL: {exc}")
        return 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
