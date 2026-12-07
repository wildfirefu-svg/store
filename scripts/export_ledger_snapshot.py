#!/usr/bin/env python3
"""Export a small, git-trackable projection of the run ledger.

The full ledger (``evidence-index.json``) is tens of megabytes of raw gate
output and stays out of git. This script projects the parts that answer
"what was run, against which artifact, with which hash, and what was the
verdict" so the audit trail survives a disk loss.

Usage:
    python scripts/export_ledger_snapshot.py
    python scripts/export_ledger_snapshot.py --index path/to/evidence-index.json \
        --out path/to/ledger-snapshot.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INDEX = (
    REPO_ROOT
    / "docs"
    / "acceptance"
    / "software-delivery"
    / "r13-2026-10-22"
    / "evidence-index.json"
)
DEFAULT_OUT = DEFAULT_INDEX.with_name("ledger-snapshot.json")

# Long free-text fields (summaries, stdout tails, notes) are truncated so the
# snapshot stays small; the full text remains in the untracked ledger.
MAX_TEXT = 400
# Per-artifact metadata is the load-bearing part of an entry; keep it whole.
ARTIFACT_KEYS = ("path", "sha256", "bytes")


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _project_artifacts(raw: object) -> object:
    """``artifacts`` is stored as a JSON string in newer entries."""
    if isinstance(raw, str):
        try:
            parsed = json.loads(raw)
        except (ValueError, TypeError):
            return _truncate(raw)
        return _project_artifacts(parsed)
    if isinstance(raw, list):
        out = []
        for item in raw:
            if isinstance(item, dict):
                kept = {k: item[k] for k in ARTIFACT_KEYS if k in item}
                # Revision chains answer "how often was this re-pinned"; the
                # full chain can run to hundreds of records and blows the
                # snapshot budget, so keep both ends and the count.
                revs = item.get("revisions")
                if isinstance(revs, list):
                    if len(revs) <= 3:
                        kept["revisions"] = [_truncate(r) for r in revs]
                    else:
                        kept["revisions"] = {
                            "count": len(revs),
                            "first": _truncate(revs[0]),
                            "last": _truncate(revs[-1]),
                        }
                elif revs is not None:
                    kept["revisions"] = _truncate(revs)
                out.append(kept or _truncate(item))
            else:
                out.append(_truncate(item))
        return out
    return _truncate(raw)


def _truncate(value: object) -> object:
    if isinstance(value, str) and len(value) > MAX_TEXT:
        return value[:MAX_TEXT] + f"…[{len(value)} chars]"
    if isinstance(value, dict):
        return {k: _truncate(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_truncate(v) for v in value]
    return value


def _project_entry(entry: dict) -> dict:
    out = {}
    for key, value in entry.items():
        if key == "artifacts":
            out[key] = _project_artifacts(value)
        elif key in ("summary", "notes", "stdout_tail", "cmd", "command"):
            out[key] = _truncate(value)
        else:
            out[key] = value
    return out


def build_snapshot(index_path: Path) -> dict:
    data = json.loads(index_path.read_text(encoding="utf-8"))
    entries = data.get("entries") or []
    evidence = data.get("evidence") or []
    return {
        "schema": "ledger-snapshot@1",
        "source": {
            "path": index_path.relative_to(REPO_ROOT).as_posix(),
            "sha256": _sha256(index_path),
            "bytes": index_path.stat().st_size,
        },
        "run_id": data.get("run_id"),
        "generated_at": data.get("generated_at"),
        "updated_at": data.get("updated_at"),
        "interpreter": data.get("interpreter"),
        "counts": {
            "entries": len(entries),
            "evidence": len(evidence),
            "errata": len(data.get("errata") or []),
        },
        "errata": data.get("errata") or [],
        "entries": [_project_entry(e) for e in entries],
        "evidence": [_project_entry(e) for e in evidence],
        "truncation": {
            "max_text_chars": MAX_TEXT,
            "note": "full text lives in the untracked evidence-index.json",
        },
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--index", type=Path, default=DEFAULT_INDEX)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args(argv)

    if not args.index.is_file():
        print(f"error: ledger not found: {args.index}", file=sys.stderr)
        return 2

    snapshot = build_snapshot(args.index)
    payload = json.dumps(snapshot, ensure_ascii=False, separators=(",", ":")) + "\n"
    # Write bytes, not text: Path.write_text() translates "\n" to the platform
    # separator, which turned the trailing newline into CRLF on Windows even
    # though the repository stores this tracked file with LF.
    args.out.write_bytes(payload.encode("utf-8"))
    size = args.out.stat().st_size
    print(
        f"wrote {args.out.relative_to(REPO_ROOT).as_posix()} "
        f"({size:,} bytes, {snapshot['counts']['entries']} entries)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
