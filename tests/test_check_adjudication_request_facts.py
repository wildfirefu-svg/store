"""`check_adjudication_request_facts.py` 的隔离夹具（e455）。"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    'check_adjudication_request_facts',
    ROOT / 'scripts/check_adjudication_request_facts.py')
mod = importlib.util.module_from_spec(_spec)
assert _spec and _spec.loader
sys.modules.setdefault('check_adjudication_request_facts', mod)
_spec.loader.exec_module(mod)

TABLE = """## 1. 现状基线

| 面 | 现在 | 来源 |
|---|---|---|
| 台账 | entries 449、残留 60 / open 24、链接 272 | ledger |
| 交付构建 | `20261105r126`，载荷 `491734fa99c3d8…` | manifest |
| 全量基线 | e323：3216 passed / 4 failed / 8 skipped | readiness |
| 门禁电池 | 29 门：27 pass / 2 known-fail | battery |
| 最近工程轮 | e454（一致性门） | runbook |

## 2. 需要裁定的项
"""

STATE = {
    'entries': '449',
    'residues_total': '60',
    'residues_open': '24',
    'links_checked': '272',
    'delivery_build': '20261105r126',
    'delivery_payload_sha256': '491734fa99c3d8' + '0' * 48,
    'latest_fullsuite_evidence': 'e323',
    'latest_fullsuite_numbers': '3216 passed / 4 failed / 8 skipped / 0 errors',
    'battery': {'total': 29, 'pass': 27, 'known_fail': 2},
    'latest_round': 'e454',
}


def _table(**overrides: str) -> dict[str, str]:
    table = mod.parse_table(TABLE)
    table.update(overrides)
    return table


def _state(**overrides):
    state = dict(STATE)
    state.update(overrides)
    return state


def test_parse_table_skips_header_and_separator() -> None:
    table = mod.parse_table(TABLE)
    assert '面' not in table
    assert set(mod.REQUIRED_ROWS) <= set(table)
    assert table['台账'].startswith('entries 449')


def test_matching_table_passes() -> None:
    assert mod.evaluate(_table(), _state()) == []


def test_missing_row_is_reported() -> None:
    table = mod.parse_table(TABLE)
    del table['门禁电池']
    problems = mod.evaluate(table, _state())
    assert any('缺行「门禁电池」' in p for p in problems)


@pytest.mark.parametrize(('face', 'value', 'needle'), [
    ('台账', 'entries 442、残留 60 / open 24、链接 272', 'entries'),
    ('台账', 'entries 449、残留 57 / open 24、链接 272', '残留'),
    ('台账', 'entries 449、残留 60 / open 24、链接 268', '链接'),
    ('最近工程轮', 'e447（一致性门）', '最近工程轮'),
])
def test_drifted_numbers_fail(face: str, value: str, needle: str) -> None:
    problems = mod.evaluate(_table(**{face: value}), _state())
    assert any(needle in p for p in problems)


def test_build_number_drift_fails() -> None:
    problems = mod.evaluate(_table(交付构建='`20261105r128`，载荷 `491734fa99c3d8…`'), _state())
    assert any('构建号' in p for p in problems)


def test_payload_prefix_drift_fails() -> None:
    problems = mod.evaluate(_table(交付构建='`20261105r126`，载荷 `deadbeefdeadbeef…`'), _state())
    assert any('载荷 sha 前缀' in p for p in problems)


def test_fullsuite_field_level_mismatch_fails() -> None:
    problems = mod.evaluate(
        _table(全量基线='e323：3216 passed / 4 failed / 9 skipped'), _state())
    assert any('skipped' in p for p in problems)


def test_fullsuite_must_state_passed_and_failed() -> None:
    problems = mod.evaluate(_table(全量基线='e323：3216 passed'), _state())
    assert any('必须写出 failed' in p for p in problems)


def test_fullsuite_extra_field_not_in_state_fails() -> None:
    problems = mod.evaluate(
        _table(全量基线='e323：3216 passed / 4 failed / 8 skipped / 3 超时'),
        _state(latest_fullsuite_numbers='3216 passed / 4 failed / 8 skipped'))
    assert any('机读状态里没有的项' in p for p in problems)


@pytest.mark.parametrize(('value', 'needle'), [
    ('23 门：27 pass / 2 known-fail', '门数'),
    ('29 门：21 pass / 2 known-fail', 'pass 数'),
    ('29 门：27 pass / 3 known-fail', 'known-fail 数'),
])
def test_battery_drift_fails(value: str, needle: str) -> None:
    problems = mod.evaluate(_table(门禁电池=value), _state())
    assert any(needle in p for p in problems)


def test_missing_battery_word_fails() -> None:
    problems = mod.evaluate(_table(门禁电池='共 29 道'), _state())
    assert any('找不到「门数」' in p or 'known-fail' in p for p in problems)


def _registry(tmp_path: Path, *ids: str) -> Path:
    path = tmp_path / 'residue-registry.json'
    path.write_text('{"items": [' + ', '.join(
        '{"id": "%s", "status": "open"}' % i for i in ids) + ']}', encoding='utf-8')
    return path


def test_residue_coverage_flags_unlisted(tmp_path: Path) -> None:
    reg = _registry(tmp_path, 'R-1', 'R-2')
    assert mod.residue_coverage('只提到 R-1', reg) == ['R-2']


def test_residue_coverage_clean_when_all_listed(tmp_path: Path) -> None:
    reg = _registry(tmp_path, 'R-1', 'R-2')
    assert mod.residue_coverage('R-1 与 R-2 都在这里', reg) == []


def test_residue_coverage_ignores_resolved(tmp_path: Path) -> None:
    path = tmp_path / 'residue-registry.json'
    path.write_text('{"items": [{"id": "R-9", "status": "resolved"}]}', encoding='utf-8')
    assert mod.residue_coverage('什么都没写', path) == []


def _watermark(tmp_path: Path, entries: int = 514, max_id: str = 'e519') -> Path:
    path = tmp_path / 'evidence-index-watermark.json'
    path.write_text('{"entries": %d, "max_id": "%s"}' % (entries, max_id), encoding='utf-8')
    return path


def test_watermark_mismatch_reports_both_fields(tmp_path: Path) -> None:
    wm = _watermark(tmp_path)
    problems = mod.watermark_problems('未下调水位线（现 459/e464，只允许上调）', wm)
    assert any('459' in p and '514' in p for p in problems)
    assert any('e464' in p and 'e519' in p for p in problems)


def test_watermark_matching_passes(tmp_path: Path) -> None:
    wm = _watermark(tmp_path)
    assert mod.watermark_problems('水位线（现 514/e519）', wm) == []


def test_watermark_missing_sentence_fails(tmp_path: Path) -> None:
    wm = _watermark(tmp_path)
    assert mod.watermark_problems('没有那句话', wm) == [
        '缺「水位线（现 N/eNNN）」声明：裁定方看不到水位线是否被下调']


def test_latest_request_picks_highest_name(tmp_path: Path) -> None:
    (tmp_path / 'adjudication-request-20260101-r1.md').write_text('x', encoding='utf-8')
    (tmp_path / 'adjudication-request-20261231-r9.md').write_text('y', encoding='utf-8')
    assert mod.latest_request(tmp_path).name.endswith('r9.md')


def test_latest_request_missing_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        mod.latest_request(tmp_path)


def test_main_returns_two_when_no_request(tmp_path: Path) -> None:
    assert mod.main(['--root', str(tmp_path)]) == 2


def test_main_returns_one_on_stale_fixture(tmp_path: Path) -> None:
    (tmp_path / 'adjudication-request-20260101-r1.md').write_text(
        TABLE.replace('entries 449', 'entries 1'), encoding='utf-8')
    assert mod.main(['--root', str(tmp_path)]) == 1


def test_main_returns_zero_on_real_repo() -> None:
    assert mod.main([]) == 0
