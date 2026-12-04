"""Authorized M0-A byte preservation; never writes the source worktree or Git."""
from __future__ import annotations

import hashlib
import json
import shutil
import stat
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

SOURCE = Path('G:/project/agent-sanming-main')
BACKUP = Path('G:/project/agent-m0-preservation/2026-09-17-01')
RECOVERY = Path('G:/project/agent-m0-recovery/2026-09-17-01')
EVIDENCE = Path(__file__).resolve().parent
FILES = ('scripts/classic_artifacts.py', 'scripts/generate_quality_report.py',
         'tests/test_revision_rail.py')
HEAD = '4d61ec218ae0c83019f2458d6f71871e4b5f5d98'
BRANCH = 'task/rail-amendment-1.1'
WARNINGS: set[str] = set()


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def git(*args: str) -> bytes:
    p = subprocess.run(['git', '--no-optional-locks', '-C', str(SOURCE), *args],
                       capture_output=True, check=False, timeout=60)
    if p.stderr:
        WARNINGS.add(p.stderr.decode('utf-8', errors='replace'))
    if p.returncode:
        raise RuntimeError((args, p.returncode, p.stderr.decode(errors='replace')))
    return p.stdout


def describe(data: bytes) -> dict:
    return {'bytes': len(data), 'sha256': sha(data)}


def sample() -> tuple[dict, dict]:
    status = git('status', '--porcelain=v1', '-z', '-uall')
    expected = {(' M ' + p).encode() for p in FILES}
    assert set(status.rstrip(b'\0').split(b'\0')) == expected, 'dirty scope changed'
    assert git('rev-parse', 'HEAD').decode().strip() == HEAD, 'HEAD changed'
    assert git('branch', '--show-current').decode().strip() == BRANCH, 'branch changed'
    assert git('diff', '--cached', '--name-only', '-z') == b'', 'staged changes'
    index_path = Path(git('rev-parse', '--path-format=absolute', '--git-path', 'index').decode().strip())
    signature = {'head': HEAD, 'branch': BRANCH, 'status_hex': status.hex(),
                 'index_file': str(index_path), 'index_sha256': sha(index_path.read_bytes()),
                 'index_entries_sha256': sha(git('ls-files', '--stage', '-z')),
                 'files': {}}
    content = {}
    for rel in FILES:
        path = SOURCE / rel
        st = path.lstat()
        assert stat.S_ISREG(st.st_mode) and not path.is_symlink(), 'nonregular source'
        assert not (getattr(st, 'st_file_attributes', 0) & 1024), 'reparse point'
        tree = git('ls-tree', '-z', HEAD, '--', rel)
        index = git('ls-files', '--stage', '-z', '--', rel)
        assert tree.startswith(b'100644 blob ') and index.startswith(b'100644 ')
        assert b' 0\t' in index and index.count(b'\0') == 1, 'unmerged index'
        layers = {'base': git('show', HEAD + ':' + rel),
                  'index': git('show', ':' + rel), 'worktree': path.read_bytes()}
        assert layers['base'] == layers['index'], 'index differs from baseline'
        signature['files'][rel] = {'tree_entry': tree.decode(), 'index_entry': index.decode(),
                                   'worktree_mode': st.st_mode,
                                   'file_attributes': getattr(st, 'st_file_attributes', None),
                                   'layers': {k: describe(v) for k, v in layers.items()}}
        content[rel] = layers
    return signature, content


def write_new(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as f:
        f.write(data)


def json_bytes(obj: object) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode()


def main() -> None:
    started = datetime.now(timezone.utc).isoformat()
    assert not BACKUP.exists() and not RECOVERY.exists(), 'target already exists; no overwrite'
    for dest in (BACKUP, RECOVERY, EVIDENCE):
        assert not dest.resolve().is_relative_to(SOURCE.resolve()), 'target inside source'
    first, bytes_first = sample()
    second, bytes_second = sample()
    assert first == second and bytes_first == bytes_second, 'two samples differ'
    needed = 2 * sum(len(data) for layers in bytes_first.values() for data in layers.values())
    assert shutil.disk_usage(SOURCE.drive + '/').free > needed + 1024 * 1024
    for rel, layers in bytes_first.items():
        for layer, data in layers.items():
            target = BACKUP / layer / rel
            write_new(target, data)
            assert target.read_bytes() == data, 'backup mismatch'
    # Recovery is built from the backup, never from the source or first sample.
    for rel, layers in bytes_first.items():
        for layer, data in layers.items():
            recovered = RECOVERY / layer / rel
            write_new(recovered, (BACKUP / layer / rel).read_bytes())
            assert recovered.read_bytes() == data, 'recovery mismatch'
    final, final_bytes = sample()
    assert final == first and final_bytes == bytes_first, 'source changed during preservation'
    manifest = {'schema_version': '1.0', 'scope': 'three-file WIP, not full repository backup',
                'source': str(SOURCE), 'backup': str(BACKUP), 'recovery': str(RECOVERY),
                'started_utc': started, 'finished_utc': datetime.now(timezone.utc).isoformat(),
                'authorization': 'User: 写入方已暂停，同意上述路径和方法',
                'pause_confirmation': 'user confirmation; no process termination performed',
                'tool_sha256': sha(Path(__file__).read_bytes()), 'python': sys.version,
                'state': first, 'samples_equal': True, 'source_final_equal': True,
                'backup_files_verified': 9, 'recovery_files_verified': 9,
                'staged_changes': [], 'untracked_nonignored': [],
                'excluded': ['ignored files', 'unmodified repository files', 'Git object database',
                             'environment, ACLs and timestamps'],
                'warnings': sorted(WARNINGS)}
    payload = json_bytes(manifest)
    write_new(BACKUP / 'manifest.json', payload)
    write_new(EVIDENCE / 'preservation-result.json', payload)
    readme = (
        '# M0-A recovery evidence\n\n'
        'This is a three-file WIP snapshot, not a full repository backup.\n'
        f'Base commit: `{HEAD}`. Source branch: `{BRANCH}`.\n\n'
        'Each base/index/worktree directory contains complete raw bytes for the three paths. '
        'All baseline and index files are identical; there were no staged or nonignored untracked files. '
        'The index entries and Git modes are recorded in manifest.json. No source index was changed.\n\n'
        'Recovery drill: all nine files were recreated from the backup into the separately authorized '
        'recovery directory and compared byte-for-byte with the sampled content. Source HEAD, branch, '
        'index hash, index entries, dirty path set and sampled file bytes were unchanged afterward.\n\n'
        'For a future full checkout recovery, first obtain authorization for a destination and ensure '
        'the recorded base commit and its full tree are available. Restore the recorded worktree files '
        'there, preserving the index at the recorded base state. Do not overwrite the active source '
        'worktree or run reset/checkout automatically. This drill only proves the preserved file scope; '
        'it does not prove code correctness or test success. Ignored files, environment, ACLs and '
        'timestamps are outside scope.\n'
    ).encode()
    write_new(BACKUP / 'recovery.md', readme)
    write_new(EVIDENCE / 'preservation-result.sha256', (sha(payload) + '  preservation-result.json\n').encode())
    print(json.dumps({'result': 'PASS', 'manifest_sha256': sha(payload),
                      'bytes_copied_per_directory': needed // 2, 'state': first,
                      'warnings': sorted(WARNINGS)}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
