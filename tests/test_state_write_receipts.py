"""`check_state_write_receipts.py` 的隔离夹具（e456 建门，e458 按裁定加固）。"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    'check_state_write_receipts', ROOT / 'scripts/check_state_write_receipts.py')
mod = importlib.util.module_from_spec(_spec)
assert _spec and _spec.loader
sys.modules.setdefault('check_state_write_receipts', mod)
_spec.loader.exec_module(mod)

ACC_REL = Path('docs/acceptance/software-delivery/r13-2026-10-22')
READINESS_REL = ACC_REL / 'final-acceptance-readiness.md'
ALL_SOURCES = ['evidence-index.json', 'evidence-index-watermark.json', 'residue-registry.json',
               'release-manifest.json', 'adjudication-index.md', 'fullsuite-baseline.json']
LEGACY_UUID = sorted(mod.LEGACY_MISSING_WATERMARK)[0]


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def _write(folder: Path, before: str, after: str, *, name: str = 'r000', sources=None,
           written_sources=None, prepared_final: object = False, written_final: object = False,
           before_bytes: bytes | None = None, prepared_status: str = 'PREPARED',
           written_status: str = 'WRITTEN_PENDING_SHA_REGISTRATION_AND_VERIFICATION',
           with_before_bin: bool = True, extra_payload: dict | None = None) -> Path:
    folder = folder / name
    folder.mkdir(parents=True, exist_ok=True)
    payload = {'status': prepared_status, 'before_sha256': before, 'after_sha256': after,
               'sources': {key: 'a' * 64 for key in (ALL_SOURCES if sources is None else sources)},
               'final_acceptance': prepared_final}
    (folder / 'prepared.json').write_text(json.dumps(payload), encoding='utf-8')
    written = dict(payload)
    written['status'] = written_status
    written['final_acceptance'] = written_final
    if written_sources is not None:
        written['sources'] = {key: 'a' * 64 for key in written_sources}
    if extra_payload:
        written.update(extra_payload)
    (folder / 'written.json').write_text(json.dumps(written), encoding='utf-8')
    if with_before_bin:
        (folder / 'before.bin').write_bytes(before_bytes if before_bytes is not None else b'seed-bytes')
    return folder


def _register(acc: Path, shas: list[str], *, path: str | None = None) -> None:
    target = path or str(READINESS_REL).replace('\\', '/')
    (acc).mkdir(parents=True, exist_ok=True)
    payload = {'entries': [{'id': 'e001', 'artifacts': [
        {'path': target, 'sha256': sha, 'bytes': 1} for sha in shas]}]}
    (acc / 'evidence-index.json').write_text(json.dumps(payload), encoding='utf-8')


def _root(tmp: Path, *, texts: list[str], registered: list[str] | None = None,
          readiness_text: str | None = None, extra=None) -> Path:
    """texts 是每轮写入后的文件**内容**；收据哈希由内容算出来，磁盘文件也写成同样内容。"""
    acc = tmp / ACC_REL
    (acc / 'state-write-receipts').mkdir(parents=True, exist_ok=True)
    afters = [_sha(text) for text in texts]
    _register(acc, afters[-1:] if registered is None else registered)
    readiness = tmp / READINESS_REL
    readiness.parent.mkdir(parents=True, exist_ok=True)
    readiness.write_text(texts[-1] if readiness_text is None else readiness_text, encoding='utf-8')
    for position, text in enumerate(texts):
        before = _sha('seed') if position == 0 else afters[position - 1]
        seeds = [b'seed'] + [value.encode('utf-8') for value in texts[:-1]]
        kwargs = extra(position) if extra else {}
        _write(acc / 'state-write-receipts', before, afters[position], name=f'r{position:03d}',
               before_bytes=seeds[position], **kwargs)
        folder = acc / 'state-write-receipts' / f'r{position:03d}'
        os.utime(folder, (1_000 + position, 1_000 + position))
    return tmp


def _check(root: Path):
    return mod.check(root)


def test_happy_chain_lands_in_ledger(tmp_path):
    problems, info, interrupted = _check(_root(tmp_path, texts=['a', 'b', 'c']))
    assert problems == []
    assert info['registered'] == 1 and info['successor'] == 2
    assert info['unlanded'] == 0 and interrupted == []


def test_prepared_without_written_is_pending_not_success(tmp_path):
    root = _root(tmp_path, texts=['a'])
    (root / ACC_REL / 'state-write-receipts/r000/written.json').unlink()
    problems, info, interrupted = _check(root)
    assert interrupted == ['r000']
    assert info['registered'] == 0          # 中断现场不得算作已登记
    assert not any('既没有 prepared.json 也没有 written.json' in p for p in problems)


def test_empty_receipt_dir_fails(tmp_path):
    root = _root(tmp_path, texts=['a'])
    folder = root / ACC_REL / 'state-write-receipts/r000'
    (folder / 'prepared.json').unlink()
    (folder / 'written.json').unlink()
    problems, _, _ = _check(root)
    assert any('既没有 prepared.json 也没有 written.json' in p for p in problems)


def test_written_only_fails(tmp_path):
    root = _root(tmp_path, texts=['a'])
    (root / ACC_REL / 'state-write-receipts/r000/prepared.json').unlink()
    problems, _, _ = _check(root)
    assert any('只有 written.json' in p for p in problems)


def test_non_object_json_is_structured_failure(tmp_path):
    root = _root(tmp_path, texts=['a'])
    (root / ACC_REL / 'state-write-receipts/r000/written.json').write_text('[1, 2, 3]', encoding='utf-8')
    problems, _, _ = _check(root)          # 不得抛 AttributeError
    assert any('顶层不是对象' in p for p in problems)


def test_missing_release_manifest_fails_even_for_legacy_uuid(tmp_path):
    legacy_sources = [key for key in ALL_SOURCES if key != 'evidence-index-watermark.json']
    root = _root(tmp_path, texts=['a'])
    shutil.rmtree(root / ACC_REL / 'state-write-receipts/r000')
    _write(root / ACC_REL / 'state-write-receipts', _sha('seed'), _sha('a'), name=LEGACY_UUID,
           sources=[key for key in legacy_sources if key != 'release-manifest.json'],
           before_bytes=b'seed')
    problems, _, _ = _check(root)
    assert any('release-manifest.json' in p for p in problems)


def test_legacy_uuid_may_lack_watermark(tmp_path):
    legacy_sources = [key for key in ALL_SOURCES if key != 'evidence-index-watermark.json']
    root = _root(tmp_path, texts=['a'])
    shutil.rmtree(root / ACC_REL / 'state-write-receipts/r000')
    _write(root / ACC_REL / 'state-write-receipts', _sha('seed'), _sha('a'), name=LEGACY_UUID,
           sources=legacy_sources, before_bytes=b'seed')
    problems, info, _ = _check(root)
    assert problems == []
    assert info['legacy_without_watermark'] == 1


def test_non_legacy_uuid_missing_watermark_fails(tmp_path):
    root = _root(tmp_path, texts=['a'])
    shutil.rmtree(root / ACC_REL / 'state-write-receipts/r000')
    _write(root / ACC_REL / 'state-write-receipts', _sha('seed'), _sha('a'), name='not-a-legacy-uuid',
           sources=[key for key in ALL_SOURCES if key != 'evidence-index-watermark.json'],
           before_bytes=b'seed')
    problems, _, _ = _check(root)
    assert any('evidence-index-watermark.json' in p for p in problems)


def test_prepared_sources_drift_fails(tmp_path):
    root = _root(tmp_path, texts=['a'])
    folder = root / ACC_REL / 'state-write-receipts/r000'
    written = json.loads((folder / 'written.json').read_text(encoding='utf-8'))
    written['sources']['residue-registry.json'] = 'b' * 64
    (folder / 'written.json').write_text(json.dumps(written), encoding='utf-8')
    problems, _, _ = _check(root)
    assert any('sources 快照不一致' in p for p in problems)


def test_prepared_final_acceptance_true_fails(tmp_path):
    root = _root(tmp_path, texts=['a'])
    folder = root / ACC_REL / 'state-write-receipts/r000'
    prepared = json.loads((folder / 'prepared.json').read_text(encoding='utf-8'))
    prepared['final_acceptance'] = True
    (folder / 'prepared.json').write_text(json.dumps(prepared), encoding='utf-8')
    problems, _, _ = _check(root)
    assert any('prepared.final_acceptance 必须严格为 false' in p for p in problems)


def test_written_final_acceptance_true_fails(tmp_path):
    root = _root(tmp_path, texts=['a'])
    folder = root / ACC_REL / 'state-write-receipts/r000'
    written = json.loads((folder / 'written.json').read_text(encoding='utf-8'))
    written['final_acceptance'] = True
    (folder / 'written.json').write_text(json.dumps(written), encoding='utf-8')
    problems, _, _ = _check(root)
    assert any('written.final_acceptance 必须严格为 false' in p for p in problems)


def test_before_bin_bytes_must_match(tmp_path):
    root = _root(tmp_path, texts=['a'])
    (root / ACC_REL / 'state-write-receipts/r000/before.bin').write_bytes(b'forged')
    problems, _, _ = _check(root)
    assert any('before.bin 字节与声明 before_sha256 不符' in p for p in problems)


def test_missing_before_bin_fails(tmp_path):
    root = _root(tmp_path, texts=['a'])
    (root / ACC_REL / 'state-write-receipts/r000/before.bin').unlink()
    problems, _, _ = _check(root)
    assert any('缺少归档原像 before.bin' in p for p in problems)


def test_leftover_candidate_bin_is_checked(tmp_path):
    root = _root(tmp_path, texts=['a'])
    (root / ACC_REL / 'state-write-receipts/r000/candidate.bin').write_bytes(b'not-the-after-bytes')
    problems, _, _ = _check(root)
    assert any('candidate.bin 与声明 after_sha256 不符' in p for p in problems)


def test_noop_cannot_use_its_own_before_as_witness(tmp_path):
    shared = _sha('a')
    root = _root(tmp_path, texts=['a'], registered=[], readiness_text='other')
    folder = root / ACC_REL / 'state-write-receipts/r000'
    for name in ('prepared.json', 'written.json'):
        payload = json.loads((folder / name).read_text(encoding='utf-8'))
        payload['before_sha256'] = shared
        payload['after_sha256'] = shared
        (folder / name).write_text(json.dumps(payload), encoding='utf-8')
    (folder / 'before.bin').write_bytes(b'a')     # 与 before_sha256 一致
    problems, info, _ = _check(root)
    assert info['unlanded'] == 1
    assert any('无法落地' in p for p in problems)


def test_earlier_receipt_before_is_not_a_successor(tmp_path):
    root = _root(tmp_path, texts=['a', 'b'], registered=[], readiness_text='other')
    # r000.after 既不在台账、也不是现行文件；r001.before 是 first（等于 r000.after）会误判——
    # 这里把 r001 的 before 改成无关值，证明「更早的 before」不能当旁证。
    folder = root / ACC_REL / 'state-write-receipts/r001'
    for name in ('prepared.json', 'written.json'):
        payload = json.loads((folder / name).read_text(encoding='utf-8'))
        payload['before_sha256'] = _sha('seed')
        (folder / name).write_text(json.dumps(payload), encoding='utf-8')
    (folder / 'before.bin').write_bytes(b'seed')
    problems, info, _ = _check(root)
    assert info['unlanded'] == 2
    assert any('无法落地' in p for p in problems)


def test_contiguous_successor_lands(tmp_path):
    root = _root(tmp_path, texts=['a', 'b'], registered=[])
    problems, info, _ = _check(root)
    assert problems == []
    assert info['successor'] == 1 and info['disk'] == 1


def test_ledger_is_read_from_the_same_root_with_backslash_paths(tmp_path):
    root = _root(tmp_path, texts=['a'], registered=[])
    _register(root / ACC_REL, [_sha('a')], path=str(READINESS_REL).replace('/', '\\'))
    problems, info, _ = _check(root)
    assert problems == []
    assert info['registered'] == 1


def test_legacy_map_revisions_only_bind_when_single_key(tmp_path):
    first = _sha('a')
    root = _root(tmp_path, texts=['a'], registered=[], readiness_text='other')
    index = root / ACC_REL / 'evidence-index.json'
    payload = {'entries': [{
        'id': 'e001',
        'sha256': {'other/file.json': 'c' * 64, str(READINESS_REL): 'd' * 64},
        'sha256_revisions': [{'sha256_previous': 'e' * 64, 'sha256_current': first}],
    }]}
    index.write_text(json.dumps(payload), encoding='utf-8')
    problems, info, _ = _check(root)
    assert info['registered'] == 0 and info['unlanded'] == 1

    payload['entries'][0]['sha256'] = {str(READINESS_REL): 'd' * 64}
    index.write_text(json.dumps(payload), encoding='utf-8')
    problems, info, _ = _check(root)
    assert info['registered'] == 1 and info['unlanded'] == 0


def test_main_reports_landing_buckets_and_exit_codes(tmp_path, capsys):
    root = _root(tmp_path, texts=['a'])
    assert mod.main(['--root', str(root)]) == 0
    out = capsys.readouterr().out
    assert 'landing:' in out and 'RESULT: PASS' in out

    (root / ACC_REL / 'state-write-receipts/r000/written.json').unlink()
    (root / ACC_REL / 'state-write-receipts/r000/before.bin').unlink()
    (root / ACC_REL / 'state-write-receipts/r000/prepared.json').unlink()
    assert mod.main(['--root', str(root)]) == 1
    assert 'RESULT: FAIL' in capsys.readouterr().out
