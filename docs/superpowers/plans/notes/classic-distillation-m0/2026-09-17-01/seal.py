"""Seal/check the explicit task 4-5 evidence member set; never overwrite a seal."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MEMBERS = sorted([
    'probe.py', 'verify.py', 'seal.py', 'inputs.json', 'anomalies.json',
    'probe-selftest.txt', 'raw-output/full-scan.json', 'raw-output/probe-output.json',
    'raw-output/independent-check.json', 'disposition.md', 'README-task4-5.md',
])


def main():
    if sys.argv[1:] not in (['--seal'], ['--check']):
        raise SystemExit('usage: seal.py --seal|--check')
    entries = []
    for rel in MEMBERS:
        path = ROOT / rel
        if path.is_symlink() or not path.is_file():
            raise ValueError('missing/nonregular member: ' + rel)
        data = path.read_bytes()
        entries.append({'path': rel, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()})
    manifest = (json.dumps(entries, sort_keys=True, ensure_ascii=False, indent=2) + '\n').encode()
    package_sha = hashlib.sha256(manifest).hexdigest()
    outputs = {
        'package-files.json': manifest,
        'package.sha256': (package_sha + '  package-files.json\n').encode(),
        'files.sha256': ''.join(e['sha256'] + '  ' + e['path'] + '\n' for e in entries).encode(),
    }
    if sys.argv[1] == '--seal':
        if any((ROOT / p).exists() for p in outputs):
            raise ValueError('seal exists: no overwrite')
        for rel, data in outputs.items():
            with (ROOT / rel).open('xb') as f:
                f.write(data)
    else:
        for rel, data in outputs.items():
            if (ROOT / rel).read_bytes() != data:
                raise ValueError('seal mismatch: ' + rel)
    print(json.dumps({'result': 'PASS', 'members': len(entries), 'package_sha256': package_sha,
                      'anomalies_sha256': next(e['sha256'] for e in entries if e['path'] == 'anomalies.json')}))


if __name__ == '__main__':
    main()
