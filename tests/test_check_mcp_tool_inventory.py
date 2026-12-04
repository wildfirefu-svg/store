"""MCP 工具清单门的隔离反例（e468）。

每个用例都在临时目录里造一份最小 `mcp_server.py` / `tests/` / `docs/user/` 与清单，
只改变一处，确认门会 FAIL 而不是「有文件就算过」。
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import check_mcp_tool_inventory as gate  # noqa: E402

SERVER = '''\
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("t")

@mcp.tool()
def bazi_paipan(year: int) -> str:
    return "{}"

@mcp.tool()
def bazi_kb_stats() -> str:
    return "{}"
'''

TEST = '''\
import mcp_server as mcp

def test_paipan():
    return mcp.bazi_paipan(1990)
'''

GOOD = """\
# MCP 工具清单

| 工具 | 状态 | 依据 |
| --- | --- | --- |
| bazi_paipan | tested | `tests/test_mcp.py` 调用 |
| bazi_kb_stats | gap | 两处都没有 |

**规模**：2 个工具 → documented 0 / tested 1 / gap 1

- documented: 0
- tested: 1
- gap: 1

## 未登记归属（gap）工具

- `bazi_kb_stats`
"""


def _acc(tmp: Path) -> Path:
    acc = tmp / gate.ACC_REL
    acc.mkdir(parents=True, exist_ok=True)
    return acc


def _root(tmp: Path, *, server: str = SERVER, test: str = TEST, docs: str = "") -> Path:
    (tmp / gate.SERVER).write_text(server, encoding="utf-8")
    (tmp / gate.TEST_DIR).mkdir(exist_ok=True)
    (tmp / gate.TEST_DIR / "test_mcp.py").write_text(test, encoding="utf-8")
    (tmp / gate.DOC_DIR).mkdir(parents=True, exist_ok=True)
    (tmp / gate.DOC_DIR / "quickstart.md").write_text(docs, encoding="utf-8")
    return tmp


def _write(tmp: Path, text: str) -> Path:
    path = _acc(tmp) / gate.INVENTORY
    path.write_text(text, encoding="utf-8")
    return path


def test_consistent_inventory_passes(tmp_path):
    root = _root(tmp_path)
    _write(tmp_path, GOOD)
    assert gate.evaluate(root, _acc(tmp_path)) == []


def test_missing_inventory_fails(tmp_path):
    root = _root(tmp_path)
    assert any("缺少 MCP 工具清单" in i for i in gate.evaluate(root, _acc(tmp_path)))


def test_tool_registered_but_missing_from_inventory(tmp_path):
    root = _root(tmp_path)
    text = GOOD.replace("| bazi_kb_stats | gap | 两处都没有 |\n", "")
    text = text.replace("- bazi_kb_stats", "- bazi_other")
    _write(tmp_path, text)
    issues = gate.evaluate(root, _acc(tmp_path))
    assert any("代码注册了工具但清单没写：bazi_kb_stats" in i for i in issues)


def test_inventory_row_for_removed_tool(tmp_path):
    root = _root(tmp_path)
    text = GOOD.replace(
        "| bazi_kb_stats | gap | 两处都没有 |",
        "| bazi_kb_stats | gap | 两处都没有 |\n| bazi_gone | gap | 两处都没有 |",
    )
    _write(tmp_path, text)
    issues = gate.evaluate(root, _acc(tmp_path))
    assert any("清单里的工具代码里已不存在：bazi_gone" in i for i in issues)


def test_status_not_recomputed(tmp_path):
    """测试已经调用它，清单却写 gap。"""
    root = _root(tmp_path, test=TEST + "\n\ndef test_stats():\n    return mcp.bazi_kb_stats()\n")
    _write(tmp_path, GOOD)
    issues = gate.evaluate(root, _acc(tmp_path))
    assert any("bazi_kb_stats: 清单写 `gap`，当场重算为 `tested`" in i for i in issues)


def test_mention_in_comment_does_not_count_as_tested(tmp_path):
    """测试文件只在注释/字符串里提到工具，不算覆盖。"""
    root = _root(tmp_path, test=TEST + '\n# mcp.bazi_kb_stats() 因为慢没写\nNOTE = "mcp.bazi_kb_stats()"\n')
    _write(tmp_path, GOOD)
    assert gate.evaluate(root, _acc(tmp_path)) == []


def test_documentation_promotes_status(tmp_path):
    """docs/user 点名工具后，按 documented 优先重算。"""
    root = _root(tmp_path, docs="调用 `bazi_paipan` 排盘。\n")
    _write(tmp_path, GOOD)
    issues = gate.evaluate(root, _acc(tmp_path))
    assert any("bazi_paipan: 清单写 `tested`，当场重算为 `documented`" in i for i in issues)


def test_basis_column_must_match_status(tmp_path):
    root = _root(tmp_path)
    _write(tmp_path, GOOD.replace("| bazi_paipan | tested | `tests/test_mcp.py` 调用 |", "| bazi_paipan | tested | 手工确认 |"))
    issues = gate.evaluate(root, _acc(tmp_path))
    assert any("「依据」列没写 `tests/`" in i for i in issues)


def test_invalid_status_word(tmp_path):
    root = _root(tmp_path)
    _write(tmp_path, GOOD.replace("| bazi_paipan | tested |", "| bazi_paipan | waived |"))
    issues = gate.evaluate(root, _acc(tmp_path))
    assert any("状态 `waived` 不在" in i for i in issues)


def test_summary_counts_must_match(tmp_path):
    root = _root(tmp_path)
    _write(tmp_path, GOOD.replace("- tested: 1", "- tested: 2"))
    issues = gate.evaluate(root, _acc(tmp_path))
    assert any("清单写 tested: 2，实际 1 个" in i for i in issues)


def test_scale_line_must_match(tmp_path):
    root = _root(tmp_path)
    _write(tmp_path, GOOD.replace("**规模**：2 个工具 → documented 0 / tested 1 / gap 1", "**规模**：2 个工具 → documented 0 / tested 2 / gap 0"))
    issues = gate.evaluate(root, _acc(tmp_path))
    assert any("清单「规模」写" in i for i in issues)


def test_gap_detail_must_equal_gap_set(tmp_path):
    root = _root(tmp_path)
    _write(tmp_path, GOOD.replace("- `bazi_kb_stats`", "- `bazi_other`"))
    issues = gate.evaluate(root, _acc(tmp_path))
    assert any("未登记归属清单漏写 gap 工具：bazi_kb_stats" in i for i in issues)
    assert any("已经不是 gap（明细过期）" in i for i in issues)


def test_duplicate_rows_are_reported(tmp_path):
    root = _root(tmp_path)
    _write(tmp_path, GOOD.replace("| bazi_kb_stats | gap | 两处都没有 |", "| bazi_kb_stats | gap | 两处都没有 |\n| bazi_kb_stats | tested | `tests/` |"))
    issues = gate.evaluate(root, _acc(tmp_path))
    assert any("同一工具写了不止一行" in i for i in issues)


def test_main_exit_codes(tmp_path, capsys):
    root = _root(tmp_path)
    _write(tmp_path, GOOD)
    argv = sys.argv
    try:
        sys.argv = ["gate", "--root", str(root), "--acc", str(_acc(tmp_path))]
        assert gate.main() == 0
        _write(tmp_path, GOOD.replace("- gap: 1", "- gap: 2"))
        assert gate.main() == 1
    finally:
        sys.argv = argv
    out = capsys.readouterr().out
    assert "tools=2" in out and "RESULT:" in out


def test_real_repository_is_consistent():
    """真实仓库：10 个工具、10 个 tested、0 个 gap。"""
    tools = gate.server_tools(gate.DEFAULT_ROOT)
    assert len(tools) == 10
    assert gate.evaluate() == []
