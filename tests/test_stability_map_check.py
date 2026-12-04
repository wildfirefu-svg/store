"""`scripts/check_stability_map.py` 的回归：计数自洽、C 行必须可核验、P/G 必须写缺口。"""

from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location("check_stability_map", ROOT / "scripts/check_stability_map.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


HEADER = """# S 映射

| 判据 | 子句数 | C | P | G | 结论 |
|---|---|---|---|---|---|
"""


def _table(rows: str, summary: str = "| S1 场景 | 2 | 2 | 0 | 0 | 全 C |\n") -> str:
    return HEADER + summary + """
| 子句 | 条款 | 测试 | 断言 | 判定 |
|---|---|---|---|---|
""" + rows


GOOD = (
    "| S1-1 | 子句一 | `tests/test_stability_s1.py::test_s1_first_candidate_is_validated_before_publish:12` | `:20` 断言 | C |\n"
    "| S1-2 | 子句二 | `tests/test_stability_s1.py::test_s1_first_valid_candidate_publishes_v1:31` | `:40` 断言 | C |\n"
)


def test_good_map_passes(tmp_path):
    mod = _load()
    p = tmp_path / "map.md"
    p.write_text(_table(GOOD), encoding="utf-8")
    assert mod.check(p, collect=True) == []


def test_count_mismatch_is_reported(tmp_path):
    mod = _load()
    p = tmp_path / "map.md"
    p.write_text(_table(GOOD, "| S1 场景 | 3 | 2 | 0 | 0 | 全 C |\n"), encoding="utf-8")
    problems = mod.check(p, collect=False)
    assert any("不等于子句数 3" in x for x in problems)


def test_detail_count_must_match_summary(tmp_path):
    mod = _load()
    p = tmp_path / "map.md"
    p.write_text(_table(GOOD, "| S1 场景 | 2 | 2 | 0 | 0 | 全 C |\n| S2 场景 | 1 | 0 | 1 | 0 | 部分 |\n"),
                 encoding="utf-8")
    problems = mod.check(p, collect=False)
    assert any("S2: 汇总 C=0，明细 C=0" in x or "S2" in x for x in problems)


def test_c_row_without_citation_fails(tmp_path):
    mod = _load()
    p = tmp_path / "map.md"
    rows = "| S1-1 | 子句一 | 见正文 | `:20` 断言 | C |\n" + GOOD.splitlines()[1] + "\n"
    p.write_text(_table(rows), encoding="utf-8")
    problems = mod.check(p, collect=False)
    assert any("判定 C 但没给出 tests/… 断言位置" in x for x in problems)


def test_c_row_with_missing_file_fails(tmp_path):
    mod = _load()
    p = tmp_path / "map.md"
    rows = ("| S1-1 | 子句一 | `tests/test_does_not_exist.py::test_x:1` | `:20` | C |\n"
            + GOOD.splitlines()[1] + "\n")
    p.write_text(_table(rows), encoding="utf-8")
    problems = mod.check(p, collect=False)
    assert any("引用的测试文件不存在" in x for x in problems)


def test_c_row_with_line_beyond_file_fails(tmp_path):
    mod = _load()
    p = tmp_path / "map.md"
    rows = ("| S1-1 | 子句一 | `tests/test_stability_s1.py:99999` | `:20` | C |\n"
            + GOOD.splitlines()[1] + "\n")
    p.write_text(_table(rows), encoding="utf-8")
    problems = mod.check(p, collect=False)
    assert any("超出文件长度" in x for x in problems)


def test_c_row_with_renamed_node_fails_collect(tmp_path):
    mod = _load()
    p = tmp_path / "map.md"
    rows = ("| S1-1 | 子句一 | `tests/test_stability_s1.py::test_renamed_away:12` | `:20` | C |\n"
            + GOOD.splitlines()[1] + "\n")
    p.write_text(_table(rows), encoding="utf-8")
    problems = mod.check(p, collect=True)
    assert any("不在 collect-only 结果里" in x for x in problems)


def test_partial_row_must_state_gap(tmp_path):
    mod = _load()
    p = tmp_path / "map.md"
    rows = ("| S1-1 | 子句一 | `tests/test_stability_s1.py:12` | `:20` 断言 | P |\n"
            "| S1-2 | 子句二 | `tests/test_stability_s1.py:31` | `:40` 断言 | C |\n")
    p.write_text(_table(rows, "| S1 场景 | 2 | 1 | 1 | 0 | 部分 |\n"), encoding="utf-8")
    problems = mod.check(p, collect=False)
    assert any("判定 P 但没写缺口" in x for x in problems)


def test_partial_row_with_reason_passes(tmp_path):
    mod = _load()
    p = tmp_path / "map.md"
    rows = ("| S1-1 | 子句一 | `tests/test_stability_s1.py:12` | `:20` 断言 | P（缺并发条件）|\n"
            "| S1-2 | 子句二 | `tests/test_stability_s1.py::test_s1_first_valid_candidate_publishes_v1:31` | `:40` 断言 | C |\n")
    p.write_text(_table(rows, "| S1 场景 | 2 | 1 | 1 | 0 | 部分 |\n"), encoding="utf-8")
    assert mod.check(p, collect=False) == []


def test_suffixed_clause_id_is_counted(tmp_path):
    mod = _load()
    p = tmp_path / "map.md"
    rows = ("| S5-2 | 子句一 | `tests/test_stability_s1.py::test_s1_first_candidate_is_validated_before_publish:12` | `:20` | C |\n"
            "| S5-2b | 子句一变体 | `tests/test_stability_s1.py::test_s1_first_valid_candidate_publishes_v1:31` | `:40` | C |\n")
    p.write_text(_table(rows, "| S5 场景 | 2 | 2 | 0 | 0 | 全 C |\n"), encoding="utf-8")
    assert mod.check(p, collect=False) == []


def test_real_map_passes():
    """真实映射文件在静态口径下必须自洽（不跑 collect，避免测试里再起 pytest）。"""
    mod = _load()
    problems = mod.check(mod.DEFAULT_MAP, collect=False)
    assert problems == [], problems
