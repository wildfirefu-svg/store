"""R-68：知识库查询走只读 URI，build() 用独立的写连接。

裁定（2026-11-27-codex-e563-adjudication.md）三项条件：
1. 查询始终使用只读 URI，能处理中文、空格、`#`、`%` 路径；有效库可读、写入被拒；
   缺库时调用方能区分「打开失败」与「查询零命中」。
2. `build()` 使用专用写连接，成功和异常退出都释放；同一实例「查询 → 构建 → 查询」
   之后，最后一次查询仍须只读。
3. 在副本上验证，核对受保护原件前后 SHA-256，并通过 REST/MCP/离线入口定向回归。
"""

from __future__ import annotations

import hashlib
import importlib.util
import shutil
import sqlite3
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
KB_SRC = REPO / "knowledge-base" / "bazi_kb.py"
KB_DB = REPO / "knowledge-base" / "bazi_kb.db"


def _module():
    spec = importlib.util.spec_from_file_location("bazi_kb_r68", KB_SRC)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture()
def kb_copy(tmp_path: Path) -> Path:
    target = tmp_path / "kb.db"
    shutil.copy2(KB_DB, target)
    return target


def test_query_uses_read_only_uri_and_blocks_writes(kb_copy: Path):
    kb = _module().BaziKnowledgeBase(str(kb_copy))
    before = _sha256(kb_copy)
    assert kb.search_gejue("正官")
    with pytest.raises(sqlite3.OperationalError, match="readonly"):
        kb.conn.execute("DELETE FROM gejue")
    kb.close()
    assert _sha256(kb_copy) == before, "查询连接改动了库文件"


def test_original_kb_unchanged_after_queries(kb_copy: Path):
    before = _sha256(KB_DB)
    kb = _module().BaziKnowledgeBase(str(KB_DB))
    assert kb.fulltext_search("正官", 5)
    kb.close()
    assert _sha256(KB_DB) == before, "受保护原件被查询连接改动"


def test_missing_database_raises_and_is_not_created(tmp_path: Path):
    missing = tmp_path / "absent" / "kb.db"
    kb = _module().BaziKnowledgeBase(str(missing))
    with pytest.raises(Exception) as excinfo:
        kb.search_gejue("正官")
    assert getattr(excinfo.value, "knowledge_base_unavailable", False) is True
    assert not missing.exists(), "只读连接不得静默创建空库"
    assert not missing.parent.exists()


def test_zero_hit_is_not_an_error(kb_copy: Path):
    kb = _module().BaziKnowledgeBase(str(kb_copy))
    assert kb.search_gejue("完全不存在的词zzz") == []
    kb.close()


@pytest.mark.parametrize("dirname", ["含 空格", "中文 目录", "hash#tag", "percent%dir"])
def test_read_only_uri_handles_special_paths(tmp_path: Path, dirname: str):
    folder = tmp_path / dirname
    folder.mkdir()
    target = folder / "kb.db"
    shutil.copy2(KB_DB, target)
    module = _module()
    assert module._read_only_uri(str(target)).endswith("?mode=ro")
    kb = module.BaziKnowledgeBase(str(target))
    assert kb.search_gejue("正官"), f"{dirname} 下只读查询失败"
    with pytest.raises(sqlite3.OperationalError, match="readonly"):
        kb.conn.execute("DELETE FROM gejue")
    kb.close()


def test_query_build_query_keeps_last_query_read_only(tmp_path: Path):
    target = tmp_path / "built.db"
    kb = _module().BaziKnowledgeBase(str(target))
    shutil.copy2(KB_DB, target)
    assert kb.search_gejue("正官")
    kb.build()
    assert kb._write_conn is None, "build() 退出后应释放写连接"
    assert kb.search_gejue("正官"), "构建后查询应有结果"
    with pytest.raises(sqlite3.OperationalError, match="readonly"):
        kb.conn.execute("DELETE FROM gejue")
    kb.close()


def test_build_releases_write_connection_on_exception(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    module = _module()
    kb = module.BaziKnowledgeBase(str(tmp_path / "boom.db"))

    def explode(conn):
        raise RuntimeError("boom")

    monkeypatch.setattr(kb, "_import_gejue", explode)
    with pytest.raises(RuntimeError, match="boom"):
        kb.build()
    assert kb._write_conn is None, "异常退出后写连接未释放"
    assert kb.conn is None


def test_api_kb_search_reports_503_when_database_missing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    import api_server

    module = _module()
    monkeypatch.setattr(
        api_server,
        "_get_kb",
        lambda: module.BaziKnowledgeBase(str(tmp_path / "gone" / "kb.db")),
    )
    with pytest.raises(Exception) as excinfo:
        api_server.kb_search(q="正官", top=5)
    assert getattr(excinfo.value, "status_code", None) == 503
    assert excinfo.value.detail["error"] == "knowledge_base_unavailable"
