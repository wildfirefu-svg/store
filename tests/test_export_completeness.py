"""Complete export must not inherit UI pagination limits."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest


@pytest.mark.parametrize('kind', ['archives', 'chat_history'])
def test_export_keeps_all_archives_and_chat_without_changing_default_limits(tmp_path, monkeypatch, kind):
    monkeypatch.setenv('BAZI_DB_PATH', str(tmp_path / 'isolated.db'))
    script = Path(__file__).with_name('data_store.py')
    if not script.is_file():
        script = Path(__file__).resolve().parents[1] / 'data_store.py'
    spec = importlib.util.spec_from_file_location('export_store_fixture', script)
    store = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(store)
    store.save_chart('wanted', 'fixture', {'year': 1993}, {'marker': 'original'})
    store.save_chart('other', 'unrelated', {}, {})
    conn = store._get_conn()
    try:
        conn.executemany('INSERT INTO analysis_archives(id,chart_id,condition_key,narrative_text) VALUES (?,?,?,?)',
                         [(f'archive-{i}', 'wanted', f'key-{i}', f'narrative-{i}') for i in range(205)])
        conn.execute("INSERT INTO analysis_archives(id,chart_id,condition_key) VALUES ('other-archive','other','other-key')")
        conn.executemany('INSERT INTO chat_history(chart_id,role,text) VALUES (?,?,?)',
                         [('wanted', 'user', f'message-{i}') for i in range(501)])
        conn.execute("INSERT INTO chat_history(chart_id,role,text) VALUES ('other','user','other-message')")
        conn.commit()
    finally:
        conn.close()
    store.save_report('wanted', 'overview', 'known report')
    before = store.get_chart('wanted')
    bundle = store.export_chart_bundle('wanted')
    assert bundle['chart'] == before
    if kind == 'archives':
        assert {a['id'] for a in bundle['archives']} == {f'archive-{i}' for i in range(205)}
    else:
        assert [m['text'] for m in bundle['chat_history']] == [f'message-{i}' for i in range(501)]
    assert bundle['reports'] == {'overview': 'known report'}
    assert len(store.list_chart_archives('wanted')) == 50
    assert len(store.list_chart_archives('wanted', limit=999)) == 200
    assert len(store.get_chat_history('wanted')) == 500
    assert store.get_chart('wanted') == before
