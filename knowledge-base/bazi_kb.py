#!/usr/bin/env python3
"""
BaziKnowledgeBase — Unified SQLite knowledge base for BaZi analysis.
Replaces scattered JSON reads with a single indexed FTS5 database.

Usage:
    python knowledge-base/bazi_kb.py --build     # Build from JSON sources
    python knowledge-base/bazi_kb.py --stats      # Show statistics
    python knowledge-base/bazi_kb.py --search "婚姻"  # Fulltext search
"""

import argparse
import json
import os
import pathlib
import re
import sqlite3
import sys


def _resolve_kb_dir():
    """知识库数据目录：源码树就是本文件所在目录；冻结（onedir）版指向 datas 落点。

    R-51：PyInstaller 把 `knowledge-base/` 整个放进 `<安装目录>/_internal/knowledge-base`，
    而 `__file__` 在冻结版里指向 `_internal`，按它拼 db 路径会在 `_internal/bazi_kb.db`
    新建空库（`no such table` → /api/kb/search 500）。
    """
    if getattr(sys, 'frozen', False):
        base = getattr(sys, '_MEIPASS', None) or os.path.dirname(os.path.abspath(sys.executable))
        return os.path.join(base, 'knowledge-base')
    return os.path.dirname(os.path.abspath(__file__))


class KnowledgeBaseUnavailableError(RuntimeError):
    """The knowledge base file is missing or cannot be opened read-only (R-68)."""

    knowledge_base_unavailable = True


def _read_only_uri(db_path):
    """SQLite read-only URI for db_path, percent-encoding spaces, CJK, '#' and '%'."""
    return pathlib.Path(os.path.abspath(db_path)).as_uri() + "?mode=ro"


KB_DIR = _resolve_kb_dir()

# FTS5 语法记号：出现其一即按原查询语义处理，不做逐词合并（r120 §3）。
_FTS_SYNTAX = re.compile(r'["*():^]|(?<![A-Za-z])(?:AND|OR|NOT|NEAR)(?![A-Za-z])', re.IGNORECASE)


_TABLE_TOPIC_ALIASES = {
    'wuyun_liuqi': ('五运六气', '五运', '六气', '运气'),
    'yangzhai': ('阳宅', '风水'),
    'ziwei_patterns': ('紫微斗数', '紫微', '斗数'),
}


# 旧的 gejue 分类名（分类体系更名前）→ 现行名。
# 旧名在现行知识库里已无行，按旧名查询会静默返回空；别名把两端接上（R-66）。
_GEJUE_CATEGORY_ALIASES = {
    "婚姻断诀": "婚姻",
    "大运流年诀": "流年",
    "寿元疾厄诀": "疾病",
}


def _gejue_category_candidates(category):
    """给定分类名，返回依次尝试的分类（本名在前、别名在后，去重保序）。"""
    if not category:
        return []
    names = [category]
    if category in _GEJUE_CATEGORY_ALIASES:
        names.append(_GEJUE_CATEGORY_ALIASES[category])
    for old, new in _GEJUE_CATEGORY_ALIASES.items():
        if new == category and old not in names:
            names.append(old)
    return names


def _plain_multiword_terms(query):
    """普通空白分隔多词 → 词列表；单词或含 FTS 语法/引号时返回 None。"""
    text = (query or '').strip()
    if not text or _FTS_SYNTAX.search(text):
        return None
    terms = text.split()
    return terms if len(terms) >= 2 else None

class BaziKnowledgeBase:
    """Unified knowledge base backed by SQLite + FTS5."""

    def __init__(self, db_path=None):
        if db_path is None:
            db_path = os.path.join(KB_DIR, 'bazi_kb.db')
        self.db_path = db_path
        self.conn = None
        self._write_conn = None

    def _connect(self):
        """Query connection: read-only, never creates a missing database (R-68).

        A missing file raises KnowledgeBaseUnavailableError so callers can tell
        "cannot open the knowledge base" from "query matched nothing"; a plain
        connect() would silently create an empty database and return zero rows.
        """
        if self.conn is None:
            if not os.path.exists(self.db_path):
                raise KnowledgeBaseUnavailableError(
                    f"knowledge base not found: {self.db_path}"
                )
            try:
                self.conn = sqlite3.connect(_read_only_uri(self.db_path), uri=True)
            except sqlite3.OperationalError as exc:
                raise KnowledgeBaseUnavailableError(
                    f"cannot open knowledge base read-only: {self.db_path} ({exc})"
                ) from exc
            self.conn.row_factory = sqlite3.Row
            self.conn.execute("PRAGMA query_only=1")
        return self.conn

    def _write_connect(self):
        """Dedicated write connection for build(); released by build()."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA journal_mode=WAL")
        except sqlite3.OperationalError:
            pass
        return conn

    def close(self):
        for attr in ('conn', '_write_conn'):
            handle = getattr(self, attr)
            if handle is not None:
                handle.close()
                setattr(self, attr, None)

    # ============================================================
    # BUILD
    # ============================================================

    def build(self):
        if self.conn is not None:
            self.conn.close()
            self.conn = None
        conn = self._write_connect()
        self._write_conn = conn
        try:
            self._build_into(conn)
        finally:
            self._write_conn = None
            conn.close()

    def _build_into(self, conn):
        self._create_schema(conn)
        self._import_gejue(conn)
        self._import_shensha(conn)
        self._import_nayin(conn)
        self._import_shishen_combos(conn)
        self._import_ziwei_patterns(conn)
        self._import_bingyao(conn)
        self._import_xiangyi(conn)
        self._import_yangzhai(conn)
        self._import_wuyun_liuqi(conn)
        conn.commit()

    def _create_schema(self, conn):
        conn.executescript("""
            DROP TABLE IF EXISTS gejue;
            CREATE TABLE gejue (
                id TEXT PRIMARY KEY, category TEXT, tags TEXT,
                text TEXT, baihua TEXT, keywords TEXT
            );
            DROP TABLE IF EXISTS shensha;
            CREATE TABLE shensha (
                id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT,
                type TEXT, trigger TEXT, position_meaning TEXT, intensity TEXT
            );
            DROP TABLE IF EXISTS nayin;
            CREATE TABLE nayin (
                id INTEGER PRIMARY KEY AUTOINCREMENT, gan_zhi TEXT,
                nayin TEXT, wuxing TEXT, quality_desc TEXT, prefers TEXT, avoids TEXT
            );
            DROP TABLE IF EXISTS shishen_combos;
            CREATE TABLE shishen_combos (
                id INTEGER PRIMARY KEY AUTOINCREMENT, combo TEXT,
                gods TEXT, career TEXT, wealth TEXT, marriage TEXT,
                health TEXT, condition TEXT, example TEXT
            );
            DROP TABLE IF EXISTS ziwei_patterns;
            CREATE TABLE ziwei_patterns (
                id INTEGER PRIMARY KEY AUTOINCREMENT, pattern_name TEXT,
                stars TEXT, palace TEXT, meaning TEXT
            );
            DROP TABLE IF EXISTS bingyao;
            CREATE TABLE bingyao (
                id INTEGER PRIMARY KEY AUTOINCREMENT, disease TEXT,
                symptom TEXT, medicine TEXT, examples TEXT
            );
            DROP TABLE IF EXISTS xiangyi;
            CREATE TABLE xiangyi (
                id INTEGER PRIMARY KEY AUTOINCREMENT, gan_or_zhi TEXT,
                category TEXT, meaning TEXT
            );
            DROP TABLE IF EXISTS yangzhai;
            CREATE TABLE yangzhai (
                id INTEGER PRIMARY KEY AUTOINCREMENT, problem TEXT,
                solution TEXT, principle TEXT
            );
            DROP TABLE IF EXISTS wuyun_liuqi;
            CREATE TABLE wuyun_liuqi (
                id INTEGER PRIMARY KEY AUTOINCREMENT, gan_or_zhi TEXT,
                category TEXT, description TEXT
            );
            DROP TABLE IF EXISTS gejue_fts;
            CREATE VIRTUAL TABLE gejue_fts USING fts5(
                id, text, baihua, keywords,
                content='gejue', content_rowid='rowid'
            );
        """)

    def _load_json(self, filename):
        path = os.path.join(KB_DIR, filename)
        if not os.path.exists(path):
            return None
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def _import_gejue(self, conn):
        data = self._load_json('gejue.json')
        if not data:
            return
        entries = data.get('entries', [])
        for e in entries:
            tags = e.get('tags', [])
            tags_str = json.dumps(tags, ensure_ascii=False) if isinstance(tags, list) else str(tags)
            kw = e.get('keywords', '')
            if not kw and isinstance(tags, list):
                kw = ' '.join(str(t) for t in tags)
            conn.execute(
                "INSERT OR REPLACE INTO gejue (id, category, tags, text, baihua, keywords) VALUES (?,?,?,?,?,?)",
                (e['id'], e.get('category',''), tags_str, e.get('text',''), e.get('baihua',''), kw)
            )
        conn.execute("INSERT INTO gejue_fts(rowid, id, text, baihua, keywords) SELECT rowid, id, text, baihua, keywords FROM gejue")

    def _import_shensha(self, conn):
        data = self._load_json('shensha.json')
        if not data:
            return
        for e in data.get('entries', []):
            conn.execute(
                "INSERT INTO shensha (name, type, trigger, position_meaning, intensity) VALUES (?,?,?,?,?)",
                (e['name'], e.get('type',''), json.dumps(e.get('trigger',{}), ensure_ascii=False),
                 json.dumps(e.get('position_meaning',{}), ensure_ascii=False),
                 json.dumps(e.get('intensity',{}), ensure_ascii=False))
            )

    def _import_nayin(self, conn):
        data = self._load_json('nayin.json')
        if not data:
            return
        for e in data.get('entries', []):
            q = e.get('quality', {})
            conn.execute(
                "INSERT INTO nayin (gan_zhi, nayin, wuxing, quality_desc, prefers, avoids) VALUES (?,?,?,?,?,?)",
                (e['gan_zhi'], e['nayin'], e.get('wuxing',''),
                 q.get('desc','') if isinstance(q,dict) else str(q),
                 q.get('prefers','') if isinstance(q,dict) else '',
                 q.get('avoids','') if isinstance(q,dict) else '')
            )

    def _import_shishen_combos(self, conn):
        data = self._load_json('shishen-combos.json')
        if not data:
            return
        for e in data.get('combinations', []):
            m = e.get('meaning', {})
            conn.execute(
                "INSERT INTO shishen_combos (combo, gods, career, wealth, marriage, health, condition, example) VALUES (?,?,?,?,?,?,?,?)",
                (e['combo'], e.get('gods',''),
                 m.get('career','') if isinstance(m,dict) else str(m),
                 m.get('wealth','') if isinstance(m,dict) else '',
                 m.get('marriage','') if isinstance(m,dict) else '',
                 m.get('health','') if isinstance(m,dict) else '',
                 e.get('condition',''), e.get('example',''))
            )

    def _import_ziwei_patterns(self, conn):
        data = self._load_json('ziwei-patterns.json')
        if not data:
            return
        entries = data.get('entries', data.get('patterns', []))
        for e in entries:
            conn.execute(
                "INSERT INTO ziwei_patterns (pattern_name, stars, palace, meaning) VALUES (?,?,?,?)",
                (e.get('pattern_name', e.get('name','')), json.dumps(e.get('stars',e.get('star_combo',[])), ensure_ascii=False),
                 e.get('palace',''), e.get('meaning', e.get('interpretation','')))
            )

    def _import_bingyao(self, conn):
        data = self._load_json('bingyao.json')
        if not data:
            return
        for e in data.get('entries', []):
            conn.execute(
                "INSERT INTO bingyao (disease, symptom, medicine, examples) VALUES (?,?,?,?)",
                (e['disease'], e.get('symptom',''),
                 json.dumps(e.get('medicine',{}), ensure_ascii=False) if isinstance(e.get('medicine'), dict) else str(e.get('medicine','')),
                 json.dumps(e.get('examples',[]), ensure_ascii=False) if isinstance(e.get('examples'), list) else str(e.get('examples','')))
            )

    def _import_xiangyi(self, conn):
        data = self._load_json('xiangyi.json')
        if not data:
            return
        # 天干象意
        for e in data.get('tiangan', []):
            img = e.get('imagery', {})
            meaning_text = json.dumps(img, ensure_ascii=False) if isinstance(img, dict) else str(img)
            conn.execute(
                "INSERT INTO xiangyi (gan_or_zhi, category, meaning) VALUES (?,?,?)",
                (e['gan'], '天干', meaning_text)
            )
        # 地支象意
        for e in data.get('dizhi', []):
            img = e.get('imagery', {})
            meaning_text = json.dumps(img, ensure_ascii=False) if isinstance(img, dict) else str(img)
            conn.execute(
                "INSERT INTO xiangyi (gan_or_zhi, category, meaning) VALUES (?,?,?)",
                (e['zhi'], '地支', meaning_text)
            )

    def _import_yangzhai(self, conn):
        data = self._load_json('yangzhai.json')
        if not data:
            return
        for rule in data.get('rules', []):
            conn.execute(
                "INSERT INTO yangzhai (problem, solution, principle) VALUES (?,?,?)",
                (rule.get('problem',''), rule.get('solution',''), rule.get('principle',''))
            )

    def _import_wuyun_liuqi(self, conn):
        data = self._load_json('wuyun-liuqi.json')
        if not data:
            return
        for e in data.get('wuyun', []):
            conn.execute(
                "INSERT INTO wuyun_liuqi (gan_or_zhi, category, description) VALUES (?,?,?)",
                (e.get('year_gan',''), '五运', json.dumps(e, ensure_ascii=False))
            )
        for e in data.get('liuqi', []):
            conn.execute(
                "INSERT INTO wuyun_liuqi (gan_or_zhi, category, description) VALUES (?,?,?)",
                (e.get('year_zhi',''), '六气', json.dumps(e, ensure_ascii=False))
            )

    # ============================================================
    # QUERY API
    # ============================================================

    def search_gejue(self, query, category=None, top_n=5):
        conn = self._connect()
        if category:
            rows = []
            for name in _gejue_category_candidates(category):
                rows = conn.execute(
                    "SELECT * FROM gejue WHERE category=? AND (text LIKE ? OR keywords LIKE ?) LIMIT ?",
                    (name, f'%{query}%', f'%{query}%', top_n)
                ).fetchall()
                if rows:
                    break
        else:
            try:
                terms = _plain_multiword_terms(query)
                if terms is not None:
                    rows = self._search_gejue_terms(conn, terms, top_n)
                else:
                    rows = conn.execute(
                        "SELECT g.* FROM gejue g INNER JOIN (SELECT rowid, rank FROM gejue_fts WHERE gejue_fts MATCH ? ORDER BY rank LIMIT ?) f ON g.rowid = f.rowid",
                        (query, top_n)
                    ).fetchall()
            except sqlite3.OperationalError:
                rows = conn.execute(
                    "SELECT * FROM gejue WHERE text LIKE ? OR keywords LIKE ? LIMIT ?",
                    (f'%{query}%', f'%{query}%', top_n)
                ).fetchall()
        return [dict(r) for r in rows]

    def _search_gejue_terms(self, conn, terms, top_n):
        """普通多词：逐词取候选，按稳定 ID 去重保最佳 rank，再按 (rank, rowid) 截断。"""
        best = {}
        for term in terms:
            for rowid, rank in conn.execute(
                    "SELECT rowid, rank FROM gejue_fts WHERE gejue_fts MATCH ? ORDER BY rank, rowid",
                    (f'"{term}"',)):
                current = best.get(rowid)
                if current is None or rank < current:
                    best[rowid] = rank
        if not best:
            return []
        ordered = sorted(best.items(), key=lambda item: (item[1], item[0]))[:top_n]
        rowids = [rowid for rowid, _ in ordered]
        placeholders = ','.join('?' * len(rowids))
        fetched = conn.execute(
            "SELECT rowid AS _rid, * FROM gejue WHERE rowid IN (%s)" % placeholders, rowids
        ).fetchall()
        by_rowid = {}
        for row in fetched:
            record = dict(row)
            by_rowid[record.pop('_rid')] = record
        return [by_rowid[rowid] for rowid in rowids if rowid in by_rowid]

    def search_shensha(self, name):
        conn = self._connect()
        r = conn.execute("SELECT * FROM shensha WHERE name LIKE ? LIMIT 1", (f'%{name}%',)).fetchone()
        return dict(r) if r else None

    def search_nayin(self, gan, zhi):
        conn = self._connect()
        r = conn.execute("SELECT * FROM nayin WHERE gan_zhi=? LIMIT 1", (gan+zhi,)).fetchone()
        return dict(r) if r else None

    def search_shishen_combo(self, combo_name, top_n=5):
        conn = self._connect()
        rows = conn.execute(
            "SELECT * FROM shishen_combos WHERE combo LIKE ? LIMIT ?",
            (f'%{combo_name}%', top_n)
        ).fetchall()
        return [dict(r) for r in rows]

    def search_bingyao(self, query, top_n=5):
        conn = self._connect()
        q = f'%{query}%'
        rows = conn.execute(
            "SELECT * FROM bingyao WHERE disease LIKE ? OR symptom LIKE ? LIMIT ?",
            (q, q, top_n)
        ).fetchall()
        return [dict(r) for r in rows]

    def search_xiangyi(self, gan_or_zhi, top_n=10):
        conn = self._connect()
        rows = conn.execute(
            "SELECT * FROM xiangyi WHERE gan_or_zhi LIKE ? LIMIT ?",
            (f'%{gan_or_zhi}%', top_n)
        ).fetchall()
        return [dict(r) for r in rows]

    def _like_rows(self, table, columns, query, top_n):
        """多词 LIKE 命中任一列即算命中；整表主题词（如「五运六气」）直接给该表可定位记录。

        主题词不一定出现在行内容里（`wuyun_liuqi.category` 只有「五运」「六气」两值），
        因此按主题名命中时返回该表前 top_n 行，避免「表在库里但问不到」（R-67）。
        """
        terms = _plain_multiword_terms(query) or [query]
        clauses, params = [], []
        for term in terms:
            for col in columns:
                clauses.append(f'{col} LIKE ?')
                params.append(f'%{term}%')
        conn = self._connect()
        rows = conn.execute(
            f"SELECT * FROM {table} WHERE " + ' OR '.join(clauses) + ' LIMIT ?',
            (*params, top_n)
        ).fetchall()
        if not rows and any(alias in query for alias in _TABLE_TOPIC_ALIASES.get(table, ())):
            rows = conn.execute(f'SELECT * FROM {table} ORDER BY id LIMIT ?', (top_n,)).fetchall()
        return [dict(r) for r in rows]

    def search_wuyun_liuqi(self, query, top_n=5):
        rows = self._like_rows('wuyun_liuqi', ('gan_or_zhi', 'category', 'description'), query, top_n)
        for r in rows:
            r['_source'] = 'wuyun_liuqi'
            r['text'] = f"{r.get('category') or ''}（{r.get('gan_or_zhi') or ''}）：{r.get('description') or ''}"
        return rows

    def search_yangzhai(self, query, top_n=5):
        rows = self._like_rows('yangzhai', ('problem', 'solution', 'principle'), query, top_n)
        for r in rows:
            r['_source'] = 'yangzhai'
            r['text'] = f"{r.get('problem') or ''} → {r.get('solution') or ''}（{r.get('principle') or ''}）"
        return rows

    def search_ziwei_patterns(self, query, top_n=5):
        rows = self._like_rows('ziwei_patterns', ('pattern_name', 'stars', 'palace', 'meaning'), query, top_n)
        for r in rows:
            r['_source'] = 'ziwei_patterns'
            r['text'] = f"{r.get('pattern_name') or ''}（{r.get('palace') or ''}）：{r.get('meaning') or ''}"
        return rows

    def fulltext_search(self, text, top_n=10):
        """歌诀优先，其次病药，再补齐五运六气 / 阳宅 / 紫微；每源都带 text 供聊天上下文使用（R-67）。"""
        results = list(self.search_gejue(text, top_n=top_n))
        # 查询里点名了某张表的主题词（如「五运六气」）时，为该表预留至多 2 个位置：
        # 歌诀通常就能填满 top，不预留的话这三张表在聊天里永远看不到（R-67）。
        reserved = []
        for table, aliases in _TABLE_TOPIC_ALIASES.items():
            if any(alias in text for alias in aliases):
                searcher = {
                    'wuyun_liuqi': self.search_wuyun_liuqi,
                    'yangzhai': self.search_yangzhai,
                    'ziwei_patterns': self.search_ziwei_patterns,
                }[table]
                reserved = searcher(text, top_n=min(2, top_n))
                break
        for searcher, source in (
            (self.search_bingyao, 'bingyao'),
            (self.search_wuyun_liuqi, 'wuyun_liuqi'),
            (self.search_yangzhai, 'yangzhai'),
            (self.search_ziwei_patterns, 'ziwei_patterns'),
        ):
            if len(results) + len(reserved) >= top_n:
                break
            for row in searcher(text, top_n=top_n - len(results) - len(reserved)):
                row.setdefault('_source', source)
                results.append(row)
        results = results[:max(top_n - len(reserved), 0)] + reserved
        return results[:top_n]

    def stats(self):
        conn = self._connect()
        tables = ['gejue','shensha','nayin','shishen_combos','ziwei_patterns','bingyao','xiangyi','yangzhai','wuyun_liuqi']
        st = {}
        for t in tables:
            try:
                st[t] = conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            except sqlite3.OperationalError:
                st[t] = 0
        return st


# ============================================================
# CLI
# ============================================================

def main():
    ap = argparse.ArgumentParser(description='BaziKnowledgeBase CLI')
    ap.add_argument('--build', action='store_true', help='Build database from JSON sources')
    ap.add_argument('--db', default=None, help='Database path')
    ap.add_argument('--stats', action='store_true', help='Show statistics')
    ap.add_argument('--search', help='Fulltext search query')
    args = ap.parse_args()

    kb = BaziKnowledgeBase(db_path=args.db)

    if args.build:
        kb.build()
        print(f'Built: {kb.db_path}')
        for t, c in kb.stats().items():
            print(f'  {t}: {c}')
    elif args.stats:
        for t, c in kb.stats().items():
            print(f'{t}: {c}')
    elif args.search:
        results = kb.fulltext_search(args.search)
        for i, r in enumerate(results):
            text = r.get('text', str(r)[:120])
            print(f'{i+1}. {text[:120]}')
    else:
        ap.print_help()

    kb.close()

if __name__ == '__main__':
    main()
