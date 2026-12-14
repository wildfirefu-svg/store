#!/usr/bin/env python3
"""
SQLite persistence layer for BaZi analysis data.
Stores charts, chat history, and reports — survives app restarts.

Tables:
  - charts: mingzhu list with birth info + chart data
  - chat_history: per-chart chat messages
  - reports: per-chart report cache (tab → content)
"""
import gc
import hashlib
import json
import os
import sqlite3
import sys
import threading
import time
import uuid

from user_data import default_db_path as _default_db_path
from user_data import migrate_legacy_db as _migrate_legacy_db

DB_PATH = os.environ.get('BAZI_DB_PATH') or _default_db_path()

_conn_lock = threading.Lock()


def migrate_legacy_default_db(legacy_path=None, target_path=None):
    """D05/D08：把旧版放在程序目录的库迁移到用户库（一致性备份，不覆盖已有目标）。

    只在未显式设置 BAZI_DB_PATH 时生效；源库保留不动，迁移失败不删除任何一侧。
    frozen 升级时旧库在 exe 同目录，开发/源码模式旧库在仓库目录，两者都查。
    返回迁移后的目标路径；无需迁移时返回 None。
    """
    if os.environ.get('BAZI_DB_PATH'):
        return None
    target = target_path or _default_db_path()
    if os.path.exists(target):
        return None
    if legacy_path:
        candidates = [legacy_path]
    else:
        candidates = [os.path.join(os.path.dirname(sys.executable), 'bazi_data.db')] if getattr(sys, 'frozen', False) else []
        candidates.append(os.path.join(
            os.path.dirname(os.path.abspath(__file__)), 'bazi_data.db'))
    for legacy in candidates:
        if not os.path.isfile(legacy):
            continue
        if os.path.abspath(legacy) == os.path.abspath(target):
            continue
        migrated = _migrate_legacy_db(legacy, target)
        if migrated:
            return migrated
    return None


def _get_conn():
    """Get a thread-safe connection.

    多进程共享同一库时，SQLite 的锁竞争是正常现象：连接与 WAL 切换都必须
    排队而不是让进程启动直接崩掉（实测两个进程同时初始化会抛
    "database is locked"）。WAL 只是性能优化，多次失败后退回现有日志模式。
    """
    parent = os.path.dirname(os.path.abspath(DB_PATH))
    if parent and not os.path.isdir(parent):
        os.makedirs(parent, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout=30000")
    for _ in range(10):
        try:
            conn.execute("PRAGMA journal_mode=WAL")
            break
        except sqlite3.OperationalError:
            time.sleep(0.2)
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def _ensure_columns(conn, table, columns):
    existing = {row['name'] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    for name, definition in columns.items():
        if name not in existing:
            try:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {definition}")
            except sqlite3.OperationalError as exc:
                # R-13：PRAGMA 检查与 ALTER 之间存在跨进程 TOCTOU——多进程并发
                # init_db（如 mp_archive_server 双服务同时启动）时败者会收到
                # duplicate column name，该列已由胜者建成，属良性，吞掉即可；
                # 其余 OperationalError 原样抛出。
                if 'duplicate column name' not in str(exc):
                    raise


def init_db():
    """Create tables if they don't exist."""
    # D05/D08：旧库迁移必须在建表之前（目标库已存在时函数自身会跳过，不覆盖）
    try:
        migrate_legacy_default_db()
    except Exception:  # noqa: BLE001 - 迁移失败不阻断启动，源库保持不动
        pass
    with _conn_lock:
        try:
            conn = _get_conn()
        except sqlite3.DatabaseError as exc:
            raise RuntimeError(
                f"用户数据库损坏或无法读取（{DB_PATH}）：{exc}。"
                f"请先备份该文件，再用同目录的 .pre-restore-* 或手动备份文件恢复，或移走损坏文件后重新启动。"
            ) from exc
        try:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS charts (
                    chart_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL DEFAULT '',
                    birth_info TEXT NOT NULL DEFAULT '{}',
                    chart_data TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
                    updated_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
                );
                CREATE TABLE IF NOT EXISTS chart_versions (
                    chart_id TEXT NOT NULL,
                    version INTEGER NOT NULL,
                    name TEXT NOT NULL DEFAULT '',
                    birth_info TEXT NOT NULL DEFAULT '{}',
                    chart_data TEXT NOT NULL DEFAULT '{}',
                    content_hash TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
                    PRIMARY KEY (chart_id, version),
                    FOREIGN KEY (chart_id) REFERENCES charts(chart_id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS chat_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chart_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    text TEXT NOT NULL DEFAULT '',
                    tool TEXT,
                    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
                    FOREIGN KEY (chart_id) REFERENCES charts(chart_id) ON DELETE CASCADE
                );
                CREATE INDEX IF NOT EXISTS idx_chat_chart ON chat_history(chart_id, id);
                CREATE TABLE IF NOT EXISTS reports (
                    chart_id TEXT NOT NULL,
                    tab_id TEXT NOT NULL,
                    content TEXT NOT NULL DEFAULT '',
                    archive_id TEXT,
                    updated_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
                    PRIMARY KEY (chart_id, tab_id),
                    FOREIGN KEY (chart_id) REFERENCES charts(chart_id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS clients (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    gender TEXT CHECK(gender IN ('male', 'female')),
                    birth_year INTEGER,
                    birth_month INTEGER,
                    birth_day INTEGER,
                    birth_hour INTEGER,
                    birth_minute INTEGER DEFAULT 0,
                    birth_location TEXT DEFAULT 'Beijing',
                    tags TEXT NOT NULL DEFAULT '[]',
                    notes TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
                    updated_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
                );
                CREATE TABLE IF NOT EXISTS client_charts (
                    client_id TEXT NOT NULL,
                    chart_id TEXT NOT NULL,
                    relation TEXT NOT NULL DEFAULT 'primary',
                    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
                    PRIMARY KEY (client_id, chart_id),
                    FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE CASCADE,
                    FOREIGN KEY (chart_id) REFERENCES charts(chart_id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS analyses (
                    id TEXT PRIMARY KEY,
                    client_id TEXT,
                    chart_id TEXT NOT NULL,
                    analysis_type TEXT NOT NULL,
                    topic TEXT NOT NULL DEFAULT 'sihechu',
                    question TEXT NOT NULL DEFAULT '',
                    ai_text TEXT NOT NULL DEFAULT '',
                    structured_summary TEXT NOT NULL DEFAULT '{}',
                    report_tab TEXT,
                    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
                    FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE SET NULL,
                    FOREIGN KEY (chart_id) REFERENCES charts(chart_id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS feedback (
                    id TEXT PRIMARY KEY,
                    analysis_id TEXT NOT NULL,
                    dimension TEXT NOT NULL,
                    judgment_text TEXT NOT NULL,
                    is_accurate INTEGER NOT NULL CHECK(is_accurate IN (0, 1)),
                    user_comment TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
                    FOREIGN KEY (analysis_id) REFERENCES analyses(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS model_outputs (
                    id TEXT PRIMARY KEY,
                    analysis_id TEXT,
                    chart_id TEXT,
                    client_id TEXT,
                    provider TEXT,
                    model TEXT,
                    method TEXT,
                    prompt_version TEXT,
                    reasoning_protocol TEXT,
                    domain TEXT,
                    question TEXT,
                    input_hash TEXT,
                    raw_prompt TEXT,
                    raw_output TEXT,
                    parsed_answer TEXT,
                    structured_reasoning_json TEXT,
                    latency_ms INTEGER,
                    token_estimate INTEGER,
                    cost_estimate REAL,
                    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
                    FOREIGN KEY (analysis_id) REFERENCES analyses(id) ON DELETE SET NULL,
                    FOREIGN KEY (chart_id) REFERENCES charts(chart_id) ON DELETE CASCADE,
                    FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE SET NULL
                );
                CREATE INDEX IF NOT EXISTS idx_clients_updated ON clients(updated_at);
                CREATE INDEX IF NOT EXISTS idx_client_charts_client ON client_charts(client_id);
                CREATE INDEX IF NOT EXISTS idx_analyses_client ON analyses(client_id, created_at);
                CREATE INDEX IF NOT EXISTS idx_analyses_chart ON analyses(chart_id, created_at);
                CREATE INDEX IF NOT EXISTS idx_feedback_analysis ON feedback(analysis_id);
                CREATE INDEX IF NOT EXISTS idx_model_outputs_chart_id ON model_outputs(chart_id);
                CREATE INDEX IF NOT EXISTS idx_model_outputs_analysis_id ON model_outputs(analysis_id);
                CREATE INDEX IF NOT EXISTS idx_model_outputs_prompt_version ON model_outputs(prompt_version);
                CREATE TABLE IF NOT EXISTS analysis_archives (
                    id TEXT PRIMARY KEY,
                    chart_id TEXT NOT NULL,
                    condition_key TEXT NOT NULL,
                    condition_factors TEXT NOT NULL DEFAULT '{}',
                    analysis_type TEXT NOT NULL DEFAULT 'chat',
                    topic TEXT NOT NULL DEFAULT '',
                    period TEXT,
                    status TEXT NOT NULL DEFAULT 'candidate',
                    structured_json TEXT NOT NULL DEFAULT '{}',
                    evidence_json TEXT NOT NULL DEFAULT '[]',
                    narrative_text TEXT NOT NULL DEFAULT '',
                    supersedes_id TEXT,
                    revision_reason TEXT,
                    validated_by TEXT,
                    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
                    published_at TEXT,
                    FOREIGN KEY (chart_id) REFERENCES charts(chart_id) ON DELETE CASCADE
                );
                CREATE UNIQUE INDEX IF NOT EXISTS idx_archive_one_published
                    ON analysis_archives(condition_key) WHERE status = 'published';
                CREATE INDEX IF NOT EXISTS idx_archive_chart ON analysis_archives(chart_id, created_at);
                CREATE INDEX IF NOT EXISTS idx_archive_condition ON analysis_archives(condition_key, status);
                CREATE TABLE IF NOT EXISTS archive_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    archive_id TEXT NOT NULL,
                    from_status TEXT,
                    to_status TEXT NOT NULL,
                    reason TEXT NOT NULL DEFAULT '',
                    actor TEXT NOT NULL DEFAULT 'system',
                    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
                    FOREIGN KEY (archive_id) REFERENCES analysis_archives(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS benchmark_cases (
                    id TEXT PRIMARY KEY,
                    source TEXT NOT NULL DEFAULT 'internal',
                    person_id TEXT,
                    name TEXT NOT NULL DEFAULT '',
                    profile_json TEXT NOT NULL DEFAULT '{}',
                    chart_input_json TEXT NOT NULL DEFAULT '{}',
                    chart_result_json TEXT NOT NULL DEFAULT '{}',
                    verified_events_json TEXT NOT NULL DEFAULT '[]',
                    anonymized INTEGER NOT NULL DEFAULT 1,
                    license_note TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
                );
                CREATE INDEX IF NOT EXISTS idx_benchmark_cases_source ON benchmark_cases(source);
                CREATE TABLE IF NOT EXISTS benchmark_questions (
                    id TEXT PRIMARY KEY,
                    case_id TEXT NOT NULL,
                    domain TEXT NOT NULL DEFAULT 'unknown',
                    question TEXT NOT NULL DEFAULT '',
                    options_json TEXT NOT NULL DEFAULT '[]',
                    answer TEXT NOT NULL DEFAULT '',
                    expected_evidence_json TEXT NOT NULL DEFAULT '[]',
                    difficulty TEXT NOT NULL DEFAULT 'medium',
                    evaluator_notes TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
                    FOREIGN KEY (case_id) REFERENCES benchmark_cases(id) ON DELETE CASCADE
                );
                CREATE INDEX IF NOT EXISTS idx_benchmark_questions_case ON benchmark_questions(case_id);
                CREATE INDEX IF NOT EXISTS idx_benchmark_questions_domain ON benchmark_questions(domain);
                CREATE TABLE IF NOT EXISTS benchmark_runs (
                    id TEXT PRIMARY KEY,
                    dataset TEXT NOT NULL,
                    provider TEXT NOT NULL DEFAULT '',
                    model TEXT NOT NULL DEFAULT '',
                    method TEXT NOT NULL DEFAULT 'structured',
                    prompt_version TEXT NOT NULL DEFAULT '',
                    reasoning_protocol TEXT NOT NULL DEFAULT '',
                    n_cases INTEGER NOT NULL DEFAULT 0,
                    n_questions INTEGER NOT NULL DEFAULT 0,
                    accuracy REAL,
                    evidence_score REAL,
                    stability_score REAL,
                    safety_score REAL,
                    report_path TEXT NOT NULL DEFAULT '',
                    aggregate_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
                );
                CREATE INDEX IF NOT EXISTS idx_benchmark_runs_dataset ON benchmark_runs(dataset);
                CREATE INDEX IF NOT EXISTS idx_benchmark_runs_model ON benchmark_runs(model);
                CREATE TABLE IF NOT EXISTS life_events (
                    id TEXT PRIMARY KEY,
                    chart_id TEXT NOT NULL,
                    client_id TEXT,
                    event_date TEXT,
                    event_year INTEGER,
                    domain TEXT NOT NULL DEFAULT 'unknown',
                    title TEXT NOT NULL DEFAULT '',
                    description TEXT NOT NULL DEFAULT '',
                    impact_level INTEGER NOT NULL DEFAULT 3,
                    source TEXT NOT NULL DEFAULT 'user',
                    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
                    FOREIGN KEY (chart_id) REFERENCES charts(chart_id) ON DELETE CASCADE
                );
                CREATE INDEX IF NOT EXISTS idx_life_events_chart ON life_events(chart_id);
                CREATE INDEX IF NOT EXISTS idx_life_events_year ON life_events(event_year);
                CREATE INDEX IF NOT EXISTS idx_life_events_domain ON life_events(domain);
                CREATE TABLE IF NOT EXISTS conversation_summaries (
                    id TEXT PRIMARY KEY,
                    chart_id TEXT NOT NULL,
                    client_id TEXT,
                    summary_type TEXT NOT NULL DEFAULT 'general',
                    summary_text TEXT NOT NULL DEFAULT '',
                    key_facts_json TEXT NOT NULL DEFAULT '[]',
                    preference_json TEXT NOT NULL DEFAULT '{}',
                    source_output_ids_json TEXT NOT NULL DEFAULT '[]',
                    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
                    updated_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
                    FOREIGN KEY (chart_id) REFERENCES charts(chart_id) ON DELETE CASCADE
                );
            """)
            _ensure_columns(conn, 'benchmark_runs', {
                'aggregate_json': "TEXT NOT NULL DEFAULT '{}'",
            })
            _ensure_columns(conn, 'reports', {
                'archive_id': 'TEXT',
            })
            _ensure_columns(conn, 'charts', {
                'current_version': 'INTEGER NOT NULL DEFAULT 1',
            })
            _ensure_columns(conn, 'feedback', {
                'archive_id': 'TEXT',
            })
            _ensure_columns(conn, 'analysis_archives', {
                'chart_version': 'INTEGER NOT NULL DEFAULT 1',
            })
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS archive_failure_snapshots (
                    id TEXT PRIMARY KEY,
                    payload_hash TEXT NOT NULL UNIQUE,
                    condition_key TEXT NOT NULL,
                    condition_factors TEXT NOT NULL DEFAULT '{}',
                    analysis_type TEXT NOT NULL DEFAULT 'chat',
                    topic TEXT NOT NULL DEFAULT '',
                    period TEXT,
                    chart_version INTEGER NOT NULL DEFAULT 1,
                    structured_json TEXT NOT NULL DEFAULT '{}',
                    evidence_json TEXT NOT NULL DEFAULT '[]',
                    narrative_text TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
                );
                CREATE TABLE IF NOT EXISTS archive_failure_attempts (
                    attempt_id TEXT PRIMARY KEY,
                    snapshot_id TEXT NOT NULL,
                    archive_id TEXT NOT NULL,
                    attempted_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
                    failure_reason TEXT NOT NULL DEFAULT '',
                    request_version TEXT NOT NULL DEFAULT '',
                    validator_version TEXT NOT NULL DEFAULT '',
                    actor TEXT NOT NULL DEFAULT 'validator'
                );
                CREATE INDEX IF NOT EXISTS idx_failure_snapshot_condition
                    ON archive_failure_snapshots(condition_key);
                CREATE INDEX IF NOT EXISTS idx_failure_attempt_snapshot
                    ON archive_failure_attempts(snapshot_id);
                CREATE INDEX IF NOT EXISTS idx_failure_attempt_archive
                    ON archive_failure_attempts(archive_id);
                CREATE VIEW IF NOT EXISTS v_analysis_archives_effective AS
                SELECT a.id, a.chart_id, a.chart_version, a.condition_key, a.condition_factors,
                       a.analysis_type, a.topic, a.period, a.status,
                       COALESCE(NULLIF(a.structured_json, '{}'), s.structured_json, '{}') AS structured_json,
                       CASE WHEN a.evidence_json IN ('', '[]') THEN COALESCE(s.evidence_json, '[]')
                            ELSE a.evidence_json END AS evidence_json,
                       CASE WHEN a.narrative_text = '' THEN COALESCE(s.narrative_text, '')
                            ELSE a.narrative_text END AS narrative_text,
                       a.supersedes_id, a.revision_reason, a.validated_by, a.created_at, a.published_at,
                       at.attempt_id, at.failure_reason, at.request_version, at.validator_version
                FROM analysis_archives a
                LEFT JOIN archive_failure_attempts at ON at.archive_id = a.id
                LEFT JOIN archive_failure_snapshots s ON s.id = at.snapshot_id;
            """)
            # 旧库升级：把既有 charts 行回填为第 1 版（幂等，不改内容）
            conn.execute(
                """INSERT OR IGNORE INTO chart_versions
                   (chart_id, version, name, birth_info, chart_data, content_hash)
                   SELECT chart_id, 1, name, birth_info, chart_data, '' FROM charts"""
            )
            _ensure_columns(conn, 'conversation_summaries', {
                'client_id': 'TEXT',
                'summary_type': "TEXT NOT NULL DEFAULT 'general'",
                'summary_text': "TEXT NOT NULL DEFAULT ''",
                'key_facts_json': "TEXT NOT NULL DEFAULT '[]'",
                'preference_json': "TEXT NOT NULL DEFAULT '{}'",
                'source_output_ids_json': "TEXT NOT NULL DEFAULT '[]'",
                'created_at': "TEXT NOT NULL DEFAULT ''",
                'updated_at': "TEXT NOT NULL DEFAULT ''",
            })
            conn.execute("CREATE INDEX IF NOT EXISTS idx_conversation_summaries_chart ON conversation_summaries(chart_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_conversation_summaries_type ON conversation_summaries(summary_type)")
            conn.execute(
                """CREATE TABLE IF NOT EXISTS audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
                    actor TEXT NOT NULL DEFAULT 'system',
                    action TEXT NOT NULL,
                    subject_type TEXT NOT NULL,
                    subject_id TEXT,
                    detail TEXT NOT NULL DEFAULT '{}'
                )"""
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_audit_subject ON audit_log(subject_type, subject_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_audit_action ON audit_log(action)")
            conn.commit()
        finally:
            conn.close()


# ============================================================
# Charts CRUD
# ============================================================

def list_charts():
    """Return all saved charts (summary only, no raw chart_data)."""
    with _conn_lock:
        conn = _get_conn()
        try:
            rows = conn.execute(
                "SELECT chart_id, name, birth_info, created_at, updated_at FROM charts ORDER BY updated_at DESC"
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()


def _chart_content_hash(birth_info, chart_data):
    payload = json.dumps(
        {'birth_info': birth_info, 'chart_data': chart_data},
        ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(payload.encode('utf-8')).hexdigest()


def get_chart(chart_id):
    """Get current chart data by ID (charts.current_version)."""
    with _conn_lock:
        conn = _get_conn()
        try:
            row = conn.execute("SELECT * FROM charts WHERE chart_id = ?", (chart_id,)).fetchone()
            if not row:
                return None
            d = dict(row)
            d['chart_data'] = json.loads(d['chart_data'])
            d['birth_info'] = json.loads(d['birth_info'])
            d['version'] = int(d.get('current_version') or 1)
            return d
        finally:
            conn.close()


def get_chart_version(chart_id, version):
    """Read one immutable chart version (S7：改出生资料不篡改旧版本内容）。"""
    with _conn_lock:
        conn = _get_conn()
        try:
            row = conn.execute(
                "SELECT * FROM chart_versions WHERE chart_id = ? AND version = ?",
                (chart_id, int(version))).fetchone()
            if not row:
                # 缺失版本返回 None（调用方自行回落当前盘）。
                # 不可在此处调 get_chart：已持 _conn_lock（不可重入）会死锁。
                return None
            d = dict(row)
            d['chart_data'] = json.loads(d['chart_data'])
            d['birth_info'] = json.loads(d['birth_info'])
            d['version'] = int(d['version'])
            d['current_version'] = d['version']
            return d
        finally:
            conn.close()


def list_chart_versions(chart_id, limit=50):
    with _conn_lock:
        conn = _get_conn()
        try:
            rows = conn.execute(
                "SELECT version, name, content_hash, created_at FROM chart_versions"
                " WHERE chart_id = ? ORDER BY version DESC LIMIT ?",
                (chart_id, max(1, min(int(limit), 200)))).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()


def save_chart(chart_id, name, birth_info, chart_data):
    """Insert/update chart；内容变化生成新版本，旧版本内容不可变（S7）。"""
    content_hash = _chart_content_hash(birth_info, chart_data)
    birth_json = json.dumps(birth_info, ensure_ascii=False)
    chart_json = json.dumps(chart_data, ensure_ascii=False)
    with _conn_lock:
        conn = _get_conn()
        try:
            row = conn.execute(
                "SELECT current_version FROM charts WHERE chart_id = ?", (chart_id,)).fetchone()
            if not row:
                conn.execute(
                    """INSERT INTO charts (chart_id, name, birth_info, chart_data, current_version, updated_at)
                       VALUES (?, ?, ?, ?, 1, datetime('now','localtime'))""",
                    (chart_id, name, birth_json, chart_json))
                conn.execute(
                    """INSERT OR REPLACE INTO chart_versions
                       (chart_id, version, name, birth_info, chart_data, content_hash)
                       VALUES (?, 1, ?, ?, ?, ?)""",
                    (chart_id, name, birth_json, chart_json, content_hash))
                conn.commit()
                audit_log('chart_created', 'chart', chart_id, {'version': 1})
                return 1
            current = int(row['current_version'] or 1)
            existing = conn.execute(
                "SELECT content_hash FROM chart_versions WHERE chart_id=? AND version=?",
                (chart_id, current)).fetchone()
            if existing and existing['content_hash']:
                same = existing['content_hash'] == content_hash
            else:
                legacy = conn.execute(
                    "SELECT birth_info, chart_data FROM chart_versions"
                    " WHERE chart_id=? AND version=?", (chart_id, current)).fetchone()
                same = bool(legacy) and _chart_content_hash(
                    json.loads(legacy['birth_info']), json.loads(legacy['chart_data'])) == content_hash
            if same:
                conn.execute(
                    "UPDATE charts SET name=?, updated_at=datetime('now','localtime') WHERE chart_id=?",
                    (name, chart_id))
                conn.execute(
                    "UPDATE chart_versions SET name=?, content_hash=? WHERE chart_id=? AND version=?",
                    (name, content_hash, chart_id, current))
                conn.commit()
                audit_log('chart_updated', 'chart', chart_id, {'version': current})
                return current
            version = current + 1
            conn.execute(
                """INSERT INTO chart_versions (chart_id, version, name, birth_info, chart_data, content_hash)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (chart_id, version, name, birth_json, chart_json, content_hash))
            conn.execute(
                """UPDATE charts SET name=?, birth_info=?, chart_data=?, current_version=?,
                   updated_at=datetime('now','localtime') WHERE chart_id=?""",
                (name, birth_json, chart_json, version, chart_id))
            conn.commit()
            audit_log('chart_version_added', 'chart', chart_id, {'version': version})
            return version
        finally:
            conn.close()


def save_chart_partial(chart_id, name=None, birth_info=None, chart_data=None):
    """R-56：部分更新已有命盘；未传或空对象保持原值，不静默清空。

    - 已存在：只替换传入且非空的字段，随后走 save_chart（版本规则不变）。
    - 不存在：必须给出 birth_info 与 chart_data，否则抛 ValueError('incomplete_chart')。
    """
    current = get_chart(chart_id)
    if current is None:
        if not birth_info or not chart_data:
            raise ValueError('incomplete_chart')
        return save_chart(chart_id, name or '命主', birth_info, chart_data)
    merged_name = name if name else current['name']
    merged_birth = birth_info if birth_info else current['birth_info']
    merged_chart = chart_data if chart_data else current['chart_data']
    return save_chart(chart_id, merged_name, merged_birth, merged_chart)


def delete_chart(chart_id):
    """Delete a chart and every trace it left behind.

    charts 的子表（chat_history / reports / analyses / model_outputs /
    life_events / conversation_summaries / client_charts）由外键 CASCADE 处理；
    档案表、咨询事实与请求账本没有外键，必须显式清理，否则用户"删除资料"
    之后数据库里仍留着分析结论和提问记录（P10 隐私要求）。
    """
    with _conn_lock:
        conn = _get_conn()
        try:
            def _has(table):
                return conn.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)
                ).fetchone() is not None

            if _has("archive_failure_attempts") and _has("analysis_archives"):
                conn.execute(
                    "DELETE FROM archive_failure_attempts"
                    " WHERE archive_id IN (SELECT id FROM analysis_archives WHERE chart_id = ?)",
                    (chart_id,),
                )
            for table in ("archive_revisions", "analysis_archives",
                          "consultation_facts", "model_requests"):
                if _has(table):
                    conn.execute(f"DELETE FROM {table} WHERE chart_id = ?", (chart_id,))
            if _has("archive_failure_snapshots") and _has("archive_failure_attempts"):
                conn.execute(
                    "DELETE FROM archive_failure_snapshots WHERE NOT EXISTS ("
                    "SELECT 1 FROM archive_failure_attempts t WHERE t.snapshot_id = archive_failure_snapshots.id)"
                )
            conn.execute("DELETE FROM charts WHERE chart_id = ?", (chart_id,))
            conn.commit()
        finally:
            conn.close()
    audit_log('chart_deleted', 'chart', chart_id)


# ============================================================
# 统一审计日志（R-P10-4：只记身份与动作元数据，不落命主资料内容）
# ============================================================

def audit_log(action, subject_type, subject_id=None, detail=None, actor='system'):
    """追加一条审计记录；动作元数据级，不含出生资料与分析正文。

    不取 _conn_lock：本函数常在已持锁的写函数内调用（Lock 不可重入），
    自建连接依赖 WAL + busy_timeout 处理并发。
    """
    conn = _get_conn()
    try:
        conn.execute(
            "INSERT INTO audit_log (actor, action, subject_type, subject_id, detail)"
            " VALUES (?, ?, ?, ?, ?)",
            (actor, action, subject_type,
             str(subject_id) if subject_id is not None else None,
             json.dumps(detail or {}, ensure_ascii=False)),
        )
        conn.commit()
    finally:
        conn.close()


def list_audit_log(subject_type=None, subject_id=None, action=None, limit=200):
    """按主体/动作倒序查询审计记录（新→旧）。"""
    limit = max(1, min(int(limit), 500))
    sql = "SELECT id, created_at, actor, action, subject_type, subject_id, detail FROM audit_log WHERE 1=1"
    params = []
    if subject_type:
        sql += " AND subject_type = ?"
        params.append(subject_type)
    if subject_id is not None:
        sql += " AND subject_id = ?"
        params.append(str(subject_id))
    if action:
        sql += " AND action = ?"
        params.append(action)
    sql += " ORDER BY id DESC LIMIT ?"
    params.append(limit)
    with _conn_lock:
        conn = _get_conn()
        try:
            rows = conn.execute(sql, tuple(params)).fetchall()
            out = []
            for r in rows:
                item = dict(r)
                item['detail'] = _json_loads(item.get('detail'), {})
                out.append(item)
            return out
        finally:
            conn.close()


# ============================================================
# Chat History CRUD
# ============================================================

def get_chat_history(chart_id, limit=500):
    """Get chat messages for a chart, oldest first."""
    with _conn_lock:
        conn = _get_conn()
        try:
            sql = ("SELECT id, role, text, tool, created_at FROM chat_history "
                   "WHERE chart_id = ? ORDER BY id ASC")
            params = [chart_id]
            if limit is not None:
                sql += " LIMIT ?"
                params.append(limit)
            rows = conn.execute(sql, params).fetchall()
            # Convert to frontend-compatible format
            return [{'role': r['role'], 'text': r['text'], 'tool': r['tool']} for r in rows]
        finally:
            conn.close()


def append_chat_message(chart_id, role, text, tool=None):
    """Append a single chat message."""
    with _conn_lock:
        conn = _get_conn()
        try:
            conn.execute(
                "INSERT INTO chat_history (chart_id, role, text, tool) VALUES (?, ?, ?, ?)",
                (chart_id, role, text, tool)
            )
            conn.commit()
            # Keep only last 500 messages per chart
            conn.execute(
                """DELETE FROM chat_history WHERE chart_id = ? AND id NOT IN (
                    SELECT id FROM chat_history WHERE chart_id = ? ORDER BY id DESC LIMIT 500
                )""",
                (chart_id, chart_id)
            )
            conn.commit()
        finally:
            conn.close()


def clear_chat_history(chart_id):
    """Delete all chat messages for a chart."""
    with _conn_lock:
        conn = _get_conn()
        try:
            conn.execute("DELETE FROM chat_history WHERE chart_id = ?", (chart_id,))
            conn.commit()
        finally:
            conn.close()


# ============================================================
# Reports CRUD
# ============================================================

def get_reports(chart_id):
    """Get all report tabs for a chart."""
    with _conn_lock:
        conn = _get_conn()
        try:
            rows = conn.execute(
                "SELECT tab_id, content FROM reports WHERE chart_id = ?",
                (chart_id,)
            ).fetchall()
            return {r['tab_id']: r['content'] for r in rows}
        finally:
            conn.close()


def get_reports_with_archive(chart_id):
    """Get report tabs plus the archive version they were rendered from."""
    with _conn_lock:
        conn = _get_conn()
        try:
            rows = conn.execute(
                "SELECT tab_id, content, archive_id FROM reports WHERE chart_id = ?",
                (chart_id,)
            ).fetchall()
            return {r['tab_id']: {'content': r['content'], 'archive_id': r['archive_id']} for r in rows}
        finally:
            conn.close()


def save_report(chart_id, tab_id, content, archive_id=None):
    """Save/update a report tab, optionally bound to the published archive it renders."""
    with _conn_lock:
        conn = _get_conn()
        try:
            conn.execute(
                """INSERT OR REPLACE INTO reports (chart_id, tab_id, content, archive_id, updated_at)
                   VALUES (?, ?, ?, ?, datetime('now','localtime'))""",
                (chart_id, tab_id, content, archive_id)
            )
            conn.commit()
        finally:
            conn.close()


def delete_report(chart_id, tab_id):
    """Delete a specific report tab."""
    with _conn_lock:
        conn = _get_conn()
        try:
            conn.execute(
                "DELETE FROM reports WHERE chart_id = ? AND tab_id = ?",
                (chart_id, tab_id)
            )
            conn.commit()
        finally:
            conn.close()


# ============================================================
# Professional Workflow CRUD
# ============================================================

def _new_id(prefix):
    return f"{prefix}_{uuid.uuid4().hex[:16]}"


def _json_loads(value, default):
    try:
        return json.loads(value) if value else default
    except Exception:
        return default


def _client_from_row(row):
    if not row:
        return None
    d = dict(row)
    d['tags'] = _json_loads(d.get('tags'), [])
    return d


def _analysis_from_row(row):
    if not row:
        return None
    d = dict(row)
    d['structured_summary'] = _json_loads(d.get('structured_summary'), {})
    return d


def _model_output_from_row(row):
    if not row:
        return None
    d = dict(row)
    d['structured_reasoning_json'] = _json_loads(d.get('structured_reasoning_json'), {})
    return d


def create_client(data):
    client_id = data.get('id') or _new_id('client')
    tags = data.get('tags') or []
    with _conn_lock:
        conn = _get_conn()
        try:
            conn.execute(
                """INSERT INTO clients (
                    id, name, gender, birth_year, birth_month, birth_day, birth_hour,
                    birth_minute, birth_location, tags, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    client_id,
                    data.get('name') or '',
                    data.get('gender'),
                    data.get('birth_year'),
                    data.get('birth_month'),
                    data.get('birth_day'),
                    data.get('birth_hour'),
                    data.get('birth_minute', 0),
                    data.get('birth_location', 'Beijing'),
                    json.dumps(tags, ensure_ascii=False),
                    data.get('notes', ''),
                )
            )
            conn.commit()
            row = conn.execute("SELECT * FROM clients WHERE id = ?", (client_id,)).fetchone()
            return _client_from_row(row)
        finally:
            conn.close()


def list_clients(search='', tag=''):
    with _conn_lock:
        conn = _get_conn()
        try:
            if search:
                rows = conn.execute(
                    "SELECT * FROM clients WHERE name LIKE ? ORDER BY updated_at DESC",
                    (f"%{search}%",)
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM clients ORDER BY updated_at DESC").fetchall()
            clients = [_client_from_row(r) for r in rows]
            if tag:
                clients = [c for c in clients if tag in c.get('tags', [])]
            return clients
        finally:
            conn.close()


def get_client(client_id):
    with _conn_lock:
        conn = _get_conn()
        try:
            row = conn.execute("SELECT * FROM clients WHERE id = ?", (client_id,)).fetchone()
            return _client_from_row(row)
        finally:
            conn.close()


def update_client(client_id, data):
    allowed = {
        'name', 'gender', 'birth_year', 'birth_month', 'birth_day', 'birth_hour',
        'birth_minute', 'birth_location', 'tags', 'notes'
    }
    updates = []
    values = []
    for key in allowed:
        if key in data:
            updates.append(f"{key} = ?")
            value = json.dumps(data[key], ensure_ascii=False) if key == 'tags' else data[key]
            values.append(value)
    if not updates:
        return get_client(client_id)
    updates.append("updated_at = datetime('now','localtime')")
    values.append(client_id)
    with _conn_lock:
        conn = _get_conn()
        try:
            conn.execute(f"UPDATE clients SET {', '.join(updates)} WHERE id = ?", values)
            conn.commit()
            row = conn.execute("SELECT * FROM clients WHERE id = ?", (client_id,)).fetchone()
            return _client_from_row(row)
        finally:
            conn.close()


def delete_client(client_id):
    with _conn_lock:
        conn = _get_conn()
        try:
            conn.execute("DELETE FROM clients WHERE id = ?", (client_id,))
            conn.commit()
        finally:
            conn.close()


def link_client_chart(client_id, chart_id, relation='primary'):
    with _conn_lock:
        conn = _get_conn()
        try:
            conn.execute(
                """INSERT OR REPLACE INTO client_charts (client_id, chart_id, relation)
                   VALUES (?, ?, ?)""",
                (client_id, chart_id, relation)
            )
            conn.commit()
        finally:
            conn.close()


def unlink_client_chart(client_id, chart_id):
    with _conn_lock:
        conn = _get_conn()
        try:
            conn.execute("DELETE FROM client_charts WHERE client_id = ? AND chart_id = ?", (client_id, chart_id))
            conn.commit()
        finally:
            conn.close()


def get_client_for_chart(chart_id):
    with _conn_lock:
        conn = _get_conn()
        try:
            row = conn.execute(
                "SELECT client_id FROM client_charts WHERE chart_id = ? LIMIT 1",
                (chart_id,),
            ).fetchone()
            return row["client_id"] if row else None
        finally:
            conn.close()


def list_client_charts(client_id):
    with _conn_lock:
        conn = _get_conn()
        try:
            rows = conn.execute(
                """SELECT c.chart_id, c.name, c.birth_info, c.created_at, c.updated_at, cc.relation
                   FROM client_charts cc
                   JOIN charts c ON c.chart_id = cc.chart_id
                   WHERE cc.client_id = ?
                   ORDER BY cc.created_at DESC""",
                (client_id,)
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()


def save_analysis(client_id, chart_id, analysis_type, topic, question, ai_text, structured_summary=None, report_tab=None):
    analysis_id = _new_id('analysis')
    with _conn_lock:
        conn = _get_conn()
        try:
            conn.execute(
                """INSERT INTO analyses (
                    id, client_id, chart_id, analysis_type, topic, question,
                    ai_text, structured_summary, report_tab
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    analysis_id,
                    client_id,
                    chart_id,
                    analysis_type,
                    topic,
                    question,
                    ai_text,
                    json.dumps(structured_summary or {}, ensure_ascii=False),
                    report_tab,
                )
            )
            conn.commit()
            row = conn.execute("SELECT * FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
            return _analysis_from_row(row)
        finally:
            conn.close()


def get_analysis(analysis_id):
    with _conn_lock:
        conn = _get_conn()
        try:
            row = conn.execute("SELECT * FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
            return _analysis_from_row(row)
        finally:
            conn.close()


def list_client_analyses(client_id):
    with _conn_lock:
        conn = _get_conn()
        try:
            rows = conn.execute(
                "SELECT * FROM analyses WHERE client_id = ? ORDER BY created_at DESC",
                (client_id,)
            ).fetchall()
            return [_analysis_from_row(r) for r in rows]
        finally:
            conn.close()


def list_chart_analyses(chart_id):
    with _conn_lock:
        conn = _get_conn()
        try:
            rows = conn.execute(
                "SELECT * FROM analyses WHERE chart_id = ? ORDER BY created_at DESC",
                (chart_id,)
            ).fetchall()
            return [_analysis_from_row(r) for r in rows]
        finally:
            conn.close()


def save_feedback(analysis_id, dimension, judgment_text, is_accurate, user_comment='',
                  archive_id=None):
    feedback_id = _new_id('feedback')
    with _conn_lock:
        conn = _get_conn()
        try:
            conn.execute(
                """INSERT INTO feedback (
                    id, analysis_id, archive_id, dimension, judgment_text, is_accurate, user_comment
                ) VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (feedback_id, analysis_id, archive_id, dimension, judgment_text,
                 1 if is_accurate else 0, user_comment)
            )
            conn.commit()
            row = conn.execute("SELECT * FROM feedback WHERE id = ?", (feedback_id,)).fetchone()
            return dict(row)
        finally:
            conn.close()


def save_model_output(analysis_id=None, chart_id=None, client_id=None, provider=None, model=None,
                      method=None, prompt_version=None, reasoning_protocol=None, domain=None,
                      question='', input_hash='', raw_prompt='', raw_output='', parsed_answer=None,
                      structured_reasoning_json=None, latency_ms=None, token_estimate=None,
                      cost_estimate=None):
    output_id = _new_id('model_output')
    structured_reasoning_json = structured_reasoning_json if structured_reasoning_json is not None else {}
    with _conn_lock:
        conn = _get_conn()
        try:
            conn.execute(
                """INSERT INTO model_outputs (
                    id, analysis_id, chart_id, client_id, provider, model, method,
                    prompt_version, reasoning_protocol, domain, question, input_hash,
                    raw_prompt, raw_output, parsed_answer, structured_reasoning_json,
                    latency_ms, token_estimate, cost_estimate
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    output_id, analysis_id, chart_id, client_id, provider, model, method,
                    prompt_version, reasoning_protocol, domain, question, input_hash,
                    raw_prompt, raw_output, parsed_answer,
                    json.dumps(structured_reasoning_json, ensure_ascii=False),
                    latency_ms, token_estimate, cost_estimate,
                ),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM model_outputs WHERE id = ?", (output_id,)).fetchone()
            return _model_output_from_row(row)
        finally:
            conn.close()


def get_model_output(output_id):
    with _conn_lock:
        conn = _get_conn()
        try:
            row = conn.execute("SELECT * FROM model_outputs WHERE id = ?", (output_id,)).fetchone()
            return _model_output_from_row(row)
        finally:
            conn.close()


def list_model_outputs(chart_id=None, analysis_id=None, limit=50):
    try:
        limit = int(limit or 50)
    except (TypeError, ValueError):
        limit = 50
    limit = max(1, min(limit, 200))
    sql = "SELECT * FROM model_outputs"
    conditions = []
    params = []
    if chart_id:
        conditions.append("chart_id = ?")
        params.append(chart_id)
    if analysis_id:
        conditions.append("analysis_id = ?")
        params.append(analysis_id)
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    sql += " ORDER BY created_at DESC, rowid DESC LIMIT ?"
    params.append(limit)
    with _conn_lock:
        conn = _get_conn()
        try:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [_model_output_from_row(r) for r in rows]
        finally:
            conn.close()


def get_feedback_stats():
    with _conn_lock:
        conn = _get_conn()
        try:
            rows = conn.execute(
                """SELECT dimension, COUNT(*) AS total, SUM(is_accurate) AS accurate
                   FROM feedback GROUP BY dimension"""
            ).fetchall()
            dimension_accuracy = {}
            for row in rows:
                total = row['total'] or 0
                accurate = row['accurate'] or 0
                dimension_accuracy[row['dimension']] = {
                    'total': total,
                    'accurate': accurate,
                    'accuracy': round(accurate / total, 3) if total else 0,
                }
            return {'dimension_accuracy': dimension_accuracy}
        finally:
            conn.close()


# ============================================================
# Benchmark CRUD
# ============================================================

def save_benchmark_case(id, source='internal', person_id=None, name='',
                        profile_json='{}', chart_input_json='{}', chart_result_json='{}',
                        verified_events_json='[]', anonymized=1, license_note=''):
    with _conn_lock:
        conn = _get_conn()
        try:
            conn.execute(
                """INSERT OR REPLACE INTO benchmark_cases (
                    id, source, person_id, name, profile_json, chart_input_json,
                    chart_result_json, verified_events_json, anonymized, license_note
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (id, source, person_id, name, profile_json, chart_input_json,
                 chart_result_json, verified_events_json, anonymized, license_note),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM benchmark_cases WHERE id = ?", (id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()


def get_benchmark_case(case_id):
    with _conn_lock:
        conn = _get_conn()
        try:
            row = conn.execute("SELECT * FROM benchmark_cases WHERE id = ?", (case_id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()


def list_benchmark_cases(source=None, limit=50):
    try:
        limit = int(limit or 50)
    except (TypeError, ValueError):
        limit = 50
    limit = max(1, min(limit, 200))
    sql = "SELECT * FROM benchmark_cases"
    conditions = []
    params = []
    if source:
        conditions.append("source = ?")
        params.append(source)
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    sql += " ORDER BY created_at DESC LIMIT ?"
    params.append(limit)
    with _conn_lock:
        conn = _get_conn()
        try:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()


def save_benchmark_question(id, case_id, domain='unknown', question='', options_json='[]',
                            answer='', expected_evidence_json='[]', difficulty='medium',
                            evaluator_notes=''):
    with _conn_lock:
        conn = _get_conn()
        try:
            conn.execute(
                """INSERT OR REPLACE INTO benchmark_questions (
                    id, case_id, domain, question, options_json, answer,
                    expected_evidence_json, difficulty, evaluator_notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (id, case_id, domain, question, options_json, answer,
                 expected_evidence_json, difficulty, evaluator_notes),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM benchmark_questions WHERE id = ?", (id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()


def get_benchmark_question(question_id):
    with _conn_lock:
        conn = _get_conn()
        try:
            row = conn.execute("SELECT * FROM benchmark_questions WHERE id = ?", (question_id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()


def list_benchmark_questions(case_id=None, domain=None, limit=50):
    try:
        limit = int(limit or 50)
    except (TypeError, ValueError):
        limit = 50
    limit = max(1, min(limit, 200))
    sql = "SELECT * FROM benchmark_questions"
    conditions = []
    params = []
    if case_id:
        conditions.append("case_id = ?")
        params.append(case_id)
    if domain:
        conditions.append("domain = ?")
        params.append(domain)
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    sql += " ORDER BY created_at DESC LIMIT ?"
    params.append(limit)
    with _conn_lock:
        conn = _get_conn()
        try:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()


def _benchmark_run_from_row(row):
    if not row:
        return None
    item = dict(row)
    item['aggregate_json'] = _json_loads(item.get('aggregate_json'), {})
    return item


def save_benchmark_run(id, dataset, provider='', model='', method='structured',
                       prompt_version='', reasoning_protocol='', n_cases=0, n_questions=0,
                       accuracy=None, evidence_score=None, stability_score=None,
                       safety_score=None, report_path='', aggregate_json='{}'):
    with _conn_lock:
        conn = _get_conn()
        try:
            conn.execute(
                """INSERT OR REPLACE INTO benchmark_runs (
                    id, dataset, provider, model, method, prompt_version,
                    reasoning_protocol, n_cases, n_questions, accuracy,
                    evidence_score, stability_score, safety_score, report_path, aggregate_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (id, dataset, provider, model, method, prompt_version,
                 reasoning_protocol, n_cases, n_questions, accuracy,
                 evidence_score, stability_score, safety_score, report_path,
                 aggregate_json if isinstance(aggregate_json, str) else json.dumps(aggregate_json, ensure_ascii=False)),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM benchmark_runs WHERE id = ?", (id,)).fetchone()
            return _benchmark_run_from_row(row)
        finally:
            conn.close()


def get_benchmark_run(run_id):
    with _conn_lock:
        conn = _get_conn()
        try:
            row = conn.execute("SELECT * FROM benchmark_runs WHERE id = ?", (run_id,)).fetchone()
            return _benchmark_run_from_row(row)
        finally:
            conn.close()


def list_benchmark_runs(dataset=None, model=None, limit=20):
    try:
        limit = int(limit or 20)
    except (TypeError, ValueError):
        limit = 20
    limit = max(1, min(limit, 100))
    sql = "SELECT * FROM benchmark_runs"
    conditions = []
    params = []
    if dataset:
        conditions.append("dataset = ?")
        params.append(dataset)
    if model:
        conditions.append("model = ?")
        params.append(model)
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    sql += " ORDER BY created_at DESC LIMIT ?"
    params.append(limit)
    with _conn_lock:
        conn = _get_conn()
        try:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [_benchmark_run_from_row(r) for r in rows]
        finally:
            conn.close()


# ============================================================
# Life Events CRUD
# ============================================================

def save_life_event(id, chart_id, client_id=None, event_date=None, event_year=None,
                    domain='unknown', title='', description='', impact_level=3, source='user'):
    with _conn_lock:
        conn = _get_conn()
        try:
            conn.execute(
                """INSERT OR REPLACE INTO life_events (
                    id, chart_id, client_id, event_date, event_year, domain,
                    title, description, impact_level, source
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (id, chart_id, client_id, event_date, event_year, domain,
                 title, description, impact_level, source),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM life_events WHERE id = ?", (id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()


def get_life_event(event_id):
    with _conn_lock:
        conn = _get_conn()
        try:
            row = conn.execute("SELECT * FROM life_events WHERE id = ?", (event_id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()


def list_life_events(chart_id, domain=None, year=None, limit=100):
    try:
        limit = int(limit or 100)
    except (TypeError, ValueError):
        limit = 100
    limit = max(1, min(limit, 200))
    sql = "SELECT * FROM life_events WHERE chart_id = ?"
    params = [chart_id]
    if domain:
        sql += " AND domain = ?"
        params.append(domain)
    if year is not None:
        sql += " AND event_year = ?"
        params.append(year)
    sql += " ORDER BY event_year ASC, created_at ASC LIMIT ?"
    params.append(limit)
    with _conn_lock:
        conn = _get_conn()
        try:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()


def delete_life_event(event_id):
    with _conn_lock:
        conn = _get_conn()
        try:
            conn.execute("DELETE FROM life_events WHERE id = ?", (event_id,))
            conn.commit()
        finally:
            conn.close()


# ============================================================
# Conversation Summaries CRUD
# ============================================================

def save_conversation_summary(id, chart_id, client_id=None, summary_type='general',
                              summary_text='', key_facts_json='[]', preference_json='{}',
                              source_output_ids_json='[]'):
    with _conn_lock:
        conn = _get_conn()
        try:
            conn.execute(
                """INSERT OR REPLACE INTO conversation_summaries (
                    id, chart_id, client_id, summary_type, summary_text,
                    key_facts_json, preference_json, source_output_ids_json, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, datetime('now','localtime'))""",
                (id, chart_id, client_id, summary_type, summary_text,
                 key_facts_json, preference_json, source_output_ids_json),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM conversation_summaries WHERE id = ?", (id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()


def get_conversation_summary(summary_id):
    with _conn_lock:
        conn = _get_conn()
        try:
            row = conn.execute("SELECT * FROM conversation_summaries WHERE id = ?", (summary_id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()


def list_conversation_summaries(chart_id, summary_type=None, limit=20):
    try:
        limit = int(20 if limit is None else limit)
    except (TypeError, ValueError):
        limit = 20
    limit = max(1, min(limit, 100))
    sql = "SELECT * FROM conversation_summaries WHERE chart_id = ?"
    params = [chart_id]
    if summary_type:
        sql += " AND summary_type = ?"
        params.append(summary_type)
    sql += " ORDER BY updated_at DESC, rowid DESC LIMIT ?"
    params.append(limit)
    with _conn_lock:
        conn = _get_conn()
        try:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()


def get_latest_conversation_summary(chart_id, summary_type=None):
    items = list_conversation_summaries(chart_id=chart_id, summary_type=summary_type, limit=1)
    return items[0] if items else None


# ---------------------------------------------------------------------------
# 分析档案（analysis_archives / archive_events）
# 契约见 docs/superpowers/specs/2026-10-21-analysis-archive-revision-contract.md
# ---------------------------------------------------------------------------

class ArchiveConflictError(RuntimeError):
    """同条件已存在另一份 published 档案（并发发布冲突）。"""


def _archive_from_row(row):
    if not row:
        return None
    data = dict(row)
    data['structured_json'] = _json_loads(data.get('structured_json'), {})
    data['evidence_json'] = _json_loads(data.get('evidence_json'), [])
    data['condition_factors'] = _json_loads(data.get('condition_factors'), {})
    return data


def _archive_failure_payload_hash(row_dict):
    """按完整规范化失败载荷计算 SHA-256（R-17 方案 ①）。"""
    normalized = {
        'condition_key': row_dict['condition_key'],
        'condition_factors': _json_loads(row_dict.get('condition_factors'), {}),
        'analysis_type': row_dict.get('analysis_type') or 'chat',
        'topic': row_dict.get('topic') or '',
        'period': row_dict.get('period'),
        'chart_version': int(row_dict.get('chart_version') or 1),
        'structured_json': _json_loads(row_dict.get('structured_json'), {}),
        'evidence_json': _json_loads(row_dict.get('evidence_json'), []),
        'narrative_text': row_dict.get('narrative_text') or '',
    }
    encoded = json.dumps(normalized, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(encoded.encode('utf-8')).hexdigest()


def _persist_failure_dedupe(conn, raw_row, archive_id, reason, actor, validated_by=None, request_version=''):
    """把 failed 候选的正文/结构化载荷去重存入快照表，并瘦身 analysis_archives 主表行。"""
    row_dict = dict(raw_row)
    ph = _archive_failure_payload_hash(row_dict)
    candidate_snap_id = f'fsnap_{ph[:16]}'
    conn.execute(
        """INSERT INTO archive_failure_snapshots (
               id, payload_hash, condition_key, condition_factors, analysis_type,
               topic, period, chart_version, structured_json, evidence_json, narrative_text
           ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
           ON CONFLICT(payload_hash) DO NOTHING""",
        (
            candidate_snap_id,
            ph,
            row_dict['condition_key'],
            row_dict.get('condition_factors') or '{}',
            row_dict.get('analysis_type') or 'chat',
            row_dict.get('topic') or '',
            row_dict.get('period'),
            int(row_dict.get('chart_version') or 1),
            row_dict.get('structured_json') or '{}',
            row_dict.get('evidence_json') or '[]',
            row_dict.get('narrative_text') or '',
        ),
    )
    snap_row = conn.execute(
        "SELECT id FROM archive_failure_snapshots WHERE payload_hash = ?", (ph,)
    ).fetchone()
    snapshot_id = snap_row[0]
    structured_obj = _json_loads(row_dict.get('structured_json'), {})
    validator_version = validated_by or (structured_obj.get('validation') or {}).get('strategy') or ''
    conn.execute(
        """INSERT INTO archive_failure_attempts (
               attempt_id, snapshot_id, archive_id, failure_reason,
               request_version, validator_version, actor
           ) VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (_new_id('attempt'), snapshot_id, archive_id, reason or '', request_version or '', validator_version, actor or 'system'),
    )
    conn.execute(
        "UPDATE analysis_archives SET status = 'failed', structured_json = '{}',"
        " evidence_json = '[]', narrative_text = '' WHERE id = ?",
        (archive_id,),
    )


def _hydrate_archive_rows(conn, rows):
    """把已瘦身的 failed 档案行透明补全正文/结构化字段，保持对外读取契约不变。"""
    if not rows:
        return []
    items = []
    slim_ids = []
    for r in rows:
        raw = dict(r)
        item = _archive_from_row(raw)
        items.append(item)
        if (
            raw.get('status') == 'failed'
            and (
                (raw.get('narrative_text') or '') == ''
                or (raw.get('structured_json') or '{}') in ('', '{}')
                or (raw.get('evidence_json') or '[]') in ('', '[]')
            )
        ):
            slim_ids.append(raw['id'])
    if not slim_ids:
        return items
    has_attempts = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='archive_failure_attempts'"
    ).fetchone()
    if not has_attempts:
        return items
    placeholders = ','.join('?' for _ in slim_ids)
    snap_rows = conn.execute(
        f"""SELECT t.archive_id, s.structured_json, s.evidence_json, s.narrative_text
            FROM archive_failure_attempts t
            JOIN archive_failure_snapshots s ON s.id = t.snapshot_id
            WHERE t.archive_id IN ({placeholders})
            ORDER BY t.rowid DESC""",
        tuple(slim_ids),
    ).fetchall()
    by_id = {}
    for sr in snap_rows:
        aid = sr['archive_id']
        if aid not in by_id:
            by_id[aid] = sr
    for item in items:
        snap = by_id.get(item['id'])
        if not snap:
            continue
        if not item['structured_json'] and snap['structured_json']:
            item['structured_json'] = _json_loads(snap['structured_json'], {})
        if not item['evidence_json'] and snap['evidence_json']:
            item['evidence_json'] = _json_loads(snap['evidence_json'], [])
        if not item['narrative_text'] and snap['narrative_text']:
            item['narrative_text'] = snap['narrative_text'] or ''
    return items


def save_archive_candidate(
    chart_id,
    condition_key,
    condition_factors,
    analysis_type,
    topic,
    structured_json,
    evidence_json,
    narrative_text,
    *,
    period=None,
    supersedes_id=None,
    chart_version=1,
):
    """插入 status=candidate 的档案草稿；发布必须走 transition_archive。"""
    archive_id = _new_id('archive')
    with _conn_lock:
        conn = _get_conn()
        try:
            conn.execute(
                """INSERT INTO analysis_archives (
                    id, chart_id, chart_version, condition_key, condition_factors, analysis_type,
                    topic, period, status, structured_json, evidence_json,
                    narrative_text, supersedes_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'candidate', ?, ?, ?, ?)""",
                (
                    archive_id,
                    chart_id,
                    int(chart_version or 1),
                    condition_key,
                    json.dumps(condition_factors or {}, ensure_ascii=False),
                    analysis_type,
                    topic,
                    period,
                    json.dumps(structured_json or {}, ensure_ascii=False),
                    json.dumps(evidence_json or [], ensure_ascii=False),
                    narrative_text or '',
                    supersedes_id,
                ),
            )
            conn.execute(
                "INSERT INTO archive_events (archive_id, from_status, to_status, reason, actor)"
                " VALUES (?, NULL, 'candidate', 'created', 'system')",
                (archive_id,),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM analysis_archives WHERE id = ?", (archive_id,)
            ).fetchone()
            return _archive_from_row(row)
        finally:
            conn.close()


def get_archive(archive_id):
    with _conn_lock:
        conn = _get_conn()
        try:
            row = conn.execute(
                "SELECT * FROM analysis_archives WHERE id = ?", (archive_id,)
            ).fetchone()
            return _hydrate_archive_rows(conn, [row])[0] if row else None
        finally:
            conn.close()


def get_archive_by_condition(condition_key, status=None):
    sql = "SELECT * FROM analysis_archives WHERE condition_key = ?"
    params = [condition_key]
    if status:
        sql += " AND status = ?"
        params.append(status)
    sql += " ORDER BY created_at DESC, rowid DESC LIMIT 1"
    with _conn_lock:
        conn = _get_conn()
        try:
            row = conn.execute(sql, tuple(params)).fetchone()
            return _hydrate_archive_rows(conn, [row])[0] if row else None
        finally:
            conn.close()


def list_chart_archives(chart_id, status=None, limit=50):
    sql = "SELECT * FROM analysis_archives WHERE chart_id = ?"
    params = [chart_id]
    if status:
        sql += " AND status = ?"
        params.append(status)
    sql += " ORDER BY created_at DESC, rowid DESC"
    if limit is not None:
        sql += " LIMIT ?"
        params.append(max(1, min(int(limit), 200)))
    with _conn_lock:
        conn = _get_conn()
        try:
            rows = conn.execute(sql, tuple(params)).fetchall()
            return _hydrate_archive_rows(conn, rows)
        finally:
            conn.close()


def transition_archive(archive_id, to_status, *, reason='', actor='system', validated_by=None, request_version=''):
    """按状态机迁移档案；非法迁移抛 ArchiveTransitionError，发布冲突抛 ArchiveConflictError。"""
    from archive_contract import assert_publishable, validate_transition

    with _conn_lock:
        conn = _get_conn()
        try:
            row = conn.execute(
                "SELECT * FROM analysis_archives WHERE id = ?", (archive_id,)
            ).fetchone()
            if not row:
                raise KeyError(f'archive not found: {archive_id}')
            archive = _archive_from_row(row)
            source = archive['status']
            validate_transition(source, to_status)
            if to_status == 'published':
                archive['validated_by'] = validated_by or archive.get('validated_by') or 'rules-v1'
                assert_publishable(archive)
            try:
                if to_status == 'published':
                    conn.execute(
                        "UPDATE analysis_archives SET status = ?, validated_by = ?,"
                        " published_at = datetime('now','localtime') WHERE id = ?",
                        (to_status, archive['validated_by'], archive_id),
                    )
                elif to_status == 'failed':
                    _persist_failure_dedupe(
                        conn, row, archive_id, reason=reason, actor=actor,
                        validated_by=validated_by, request_version=request_version,
                    )
                else:
                    conn.execute(
                        "UPDATE analysis_archives SET status = ? WHERE id = ?",
                        (to_status, archive_id),
                    )
                conn.execute(
                    "INSERT INTO archive_events (archive_id, from_status, to_status, reason, actor)"
                    " VALUES (?, ?, ?, ?, ?)",
                    (archive_id, source, to_status, reason, actor),
                )
                conn.commit()
            except sqlite3.IntegrityError as exc:
                conn.rollback()
                raise ArchiveConflictError(str(exc)) from exc
            audit_log('archive_transition', 'archive', archive_id,
                      {'from': source, 'to': to_status, 'reason': reason}, actor=actor)
            row = conn.execute(
                "SELECT * FROM analysis_archives WHERE id = ?", (archive_id,)
            ).fetchone()
            return _hydrate_archive_rows(conn, [row])[0] if row else None
        finally:
            conn.close()


def supersede_archive(archive_id, superseded_by_id, reason=''):
    result = transition_archive(
        archive_id, 'superseded',
        reason=reason or f'superseded_by:{superseded_by_id}',
        actor='revision',
    )
    return result


def list_archive_events(archive_id):
    with _conn_lock:
        conn = _get_conn()
        try:
            rows = conn.execute(
                "SELECT * FROM archive_events WHERE archive_id = ? ORDER BY id ASC",
                (archive_id,),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()


# 咨询事实与修订提案（P06 / S6）
# 契约 docs/superpowers/specs/2026-10-21-analysis-archive-revision-contract.md：
# 事实只登记、不改出生资料；已发布档案内容不可改，变更走提案与差异记录。

_FACT_SCHEMA = (
    """
    CREATE TABLE IF NOT EXISTS consultation_facts (
        id TEXT PRIMARY KEY,
        chart_id TEXT NOT NULL,
        fact_type TEXT NOT NULL,
        fact_key TEXT NOT NULL,
        fact_value TEXT NOT NULL,
        source TEXT,
        note TEXT,
        status TEXT NOT NULL DEFAULT 'active',
        retract_reason TEXT,
        created_by TEXT,
        created_at TEXT,
        updated_at TEXT
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_fact_chart ON consultation_facts(chart_id, status)",
    """
    CREATE UNIQUE INDEX IF NOT EXISTS idx_fact_active_dedupe
        ON consultation_facts(chart_id, fact_type, fact_key, fact_value)
        WHERE status = 'active'
    """,
    """
    CREATE TABLE IF NOT EXISTS archive_revisions (
        id TEXT PRIMARY KEY,
        archive_id TEXT NOT NULL,
        chart_id TEXT NOT NULL,
        reason TEXT NOT NULL,
        fact_ids_json TEXT,
        diff_json TEXT,
        impact_scope TEXT,
        status TEXT NOT NULL DEFAULT 'proposed',
        proposed_by TEXT,
        decided_by TEXT,
        decided_at TEXT,
        created_at TEXT,
        FOREIGN KEY (archive_id) REFERENCES analysis_archives(id) ON DELETE CASCADE
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_revision_archive ON archive_revisions(archive_id, created_at)",
)


def _ensure_fact_schema(conn):
    for stmt in _FACT_SCHEMA:
        conn.execute(stmt)
    _ensure_columns(conn, 'archive_revisions', {
        'new_archive_id': 'TEXT',
        'published_at': 'TEXT',
    })


def _fact_from_row(row):
    if row is None:
        return None
    data = dict(row)
    return data


def save_consultation_fact(chart_id, fact_type, fact_key, fact_value,
                           source='user_stated', note=None, created_by='user'):
    """登记咨询事实；同 (chart, type, key, value) 的 active 事实幂等复用。"""
    import sqlite3
    from datetime import datetime as _dtm

    now = _dtm.now().astimezone().isoformat(timespec='seconds')
    with _conn_lock:
        conn = _get_conn()
        try:
            _ensure_fact_schema(conn)
            try:
                conn.execute(
                    """INSERT INTO consultation_facts
                       (id, chart_id, fact_type, fact_key, fact_value, source, note,
                        status, created_by, created_at, updated_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, 'active', ?, ?, ?)""",
                    (_new_id('fact'), chart_id, fact_type, fact_key, fact_value,
                     source, note, created_by, now, now),
                )
                conn.commit()
            except sqlite3.IntegrityError:
                conn.rollback()
                row = conn.execute(
                    """SELECT * FROM consultation_facts
                       WHERE chart_id = ? AND fact_type = ? AND fact_key = ?
                         AND fact_value = ? AND status = 'active'""",
                    (chart_id, fact_type, fact_key, fact_value),
                ).fetchone()
                return _fact_from_row(row)
            row = conn.execute(
                """SELECT * FROM consultation_facts
                   WHERE chart_id = ? AND fact_type = ? AND fact_key = ?
                     AND fact_value = ? AND status = 'active'""",
                (chart_id, fact_type, fact_key, fact_value),
            ).fetchone()
            fact = _fact_from_row(row)
            audit_log('fact_registered', 'chart', chart_id,
                      {'fact_id': fact['id'], 'fact_type': fact_type,
                       'fact_key': fact_key}, actor=created_by)
            return fact
        finally:
            conn.close()


def get_consultation_fact(fact_id):
    with _conn_lock:
        conn = _get_conn()
        try:
            _ensure_fact_schema(conn)
            row = conn.execute(
                "SELECT * FROM consultation_facts WHERE id = ?", (fact_id,)
            ).fetchone()
            return _fact_from_row(row)
        finally:
            conn.close()


def list_consultation_facts(chart_id, status='active', limit=200):
    with _conn_lock:
        conn = _get_conn()
        try:
            _ensure_fact_schema(conn)
            sql = "SELECT * FROM consultation_facts WHERE chart_id = ?"
            params = [chart_id]
            if status:
                sql += " AND status = ?"
                params.append(status)
            sql += " ORDER BY created_at ASC, id ASC LIMIT ?"
            params.append(limit)
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [_fact_from_row(r) for r in rows]
        finally:
            conn.close()


def retract_consultation_fact(fact_id, reason='', actor='user'):
    from datetime import datetime as _dtm

    now = _dtm.now().astimezone().isoformat(timespec='seconds')
    with _conn_lock:
        conn = _get_conn()
        try:
            _ensure_fact_schema(conn)
            conn.execute(
                """UPDATE consultation_facts
                   SET status = 'retracted', retract_reason = ?, updated_at = ?
                   WHERE id = ?""",
                (reason, now, fact_id),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM consultation_facts WHERE id = ?", (fact_id,)
            ).fetchone()
            fact = _fact_from_row(row)
            audit_log('fact_retracted', 'fact', fact_id,
                      {'chart_id': fact.get('chart_id'), 'reason': reason}, actor=actor)
            return fact
        finally:
            conn.close()


def save_archive_revision(archive_id, chart_id, reason, fact_ids, diff,
                          impact_scope='', proposed_by='user'):
    from datetime import datetime as _dtm

    now = _dtm.now().astimezone().isoformat(timespec='seconds')
    revision_id = _new_id('revision')
    with _conn_lock:
        conn = _get_conn()
        try:
            _ensure_fact_schema(conn)
            conn.execute(
                """INSERT INTO archive_revisions
                   (id, archive_id, chart_id, reason, fact_ids_json, diff_json,
                    impact_scope, status, proposed_by, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, 'proposed', ?, ?)""",
                (revision_id, archive_id, chart_id, reason,
                 json.dumps(list(fact_ids), ensure_ascii=False),
                 json.dumps(diff, ensure_ascii=False),
                 impact_scope, proposed_by, now),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM archive_revisions WHERE id = ?", (revision_id,)
            ).fetchone()
            revision = _revision_from_row(row)
            audit_log('revision_proposed', 'archive', archive_id,
                      {'revision_id': revision['id'], 'chart_id': chart_id,
                       'reason': reason}, actor=proposed_by)
            return revision
        finally:
            conn.close()


def _revision_from_row(row):
    if row is None:
        return None
    data = dict(row)
    data['fact_ids'] = _json_loads(data.get('fact_ids_json'), [])
    data['diff_json'] = _json_loads(data.get('diff_json'), {})
    return data


def list_archive_revisions(archive_id, limit=50):
    with _conn_lock:
        conn = _get_conn()
        try:
            _ensure_fact_schema(conn)
            rows = conn.execute(
                """SELECT * FROM archive_revisions WHERE archive_id = ?
                   ORDER BY created_at ASC, id ASC LIMIT ?""",
                (archive_id, limit),
            ).fetchall()
            return [_revision_from_row(r) for r in rows]
        finally:
            conn.close()


def get_archive_revision(revision_id):
    with _conn_lock:
        conn = _get_conn()
        try:
            _ensure_fact_schema(conn)
            row = conn.execute(
                "SELECT * FROM archive_revisions WHERE id = ?", (revision_id,)
            ).fetchone()
            return _revision_from_row(row)
        finally:
            conn.close()


def mark_revision_published(revision_id, new_archive_id, decided_by='user'):
    """修订提案 → 已发布：只写元数据，不改已发布档案内容。"""
    from datetime import datetime as _dtm

    now = _dtm.now().astimezone().isoformat(timespec='seconds')
    with _conn_lock:
        conn = _get_conn()
        try:
            _ensure_fact_schema(conn)
            conn.execute(
                """UPDATE archive_revisions
                   SET status='published', new_archive_id=?, decided_by=?, decided_at=?, published_at=?
                   WHERE id=?""",
                (new_archive_id, decided_by, now, now, revision_id),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM archive_revisions WHERE id = ?", (revision_id,)
            ).fetchone()
            revision = _revision_from_row(row)
            audit_log('revision_published', 'archive',
                      revision.get('archive_id'),
                      {'revision_id': revision_id, 'new_archive_id': new_archive_id},
                      actor=decided_by)
            return revision
        finally:
            conn.close()


# 外部模型请求账本（P06 / S5）
# 契约：崩溃、超时与响应未知都必须留下请求记录；已发布结果不丢、半成品不发布，
# 且不得在结果未知时无限重试或假装外部调用恰好发生一次。

_REQUEST_SCHEMA = (
    """
    CREATE TABLE IF NOT EXISTS model_requests (
        id TEXT PRIMARY KEY,
        chart_id TEXT,
        condition_key TEXT,
        provider TEXT,
        model TEXT,
        status TEXT NOT NULL DEFAULT 'pending',
        error TEXT,
        started_at TEXT,
        finished_at TEXT
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_request_chart ON model_requests(chart_id, started_at)",
)

REQUEST_STATUSES = ('pending', 'succeeded', 'failed', 'unknown', 'cancelled')


def _ensure_request_schema(conn):
    for stmt in _REQUEST_SCHEMA:
        conn.execute(stmt)


def start_model_request(chart_id, condition_key=None, provider=None, model=None):
    from datetime import datetime as _dtm

    now = _dtm.now().astimezone().isoformat(timespec='seconds')
    request_id = _new_id('req')
    with _conn_lock:
        conn = _get_conn()
        try:
            _ensure_request_schema(conn)
            conn.execute(
                """INSERT INTO model_requests
                   (id, chart_id, condition_key, provider, model, status, started_at)
                   VALUES (?, ?, ?, ?, ?, 'pending', ?)""",
                (request_id, chart_id, condition_key, provider, model, now),
            )
            conn.commit()
            return request_id
        finally:
            conn.close()


def finish_model_request(request_id, status, error=None):
    from datetime import datetime as _dtm

    if status not in REQUEST_STATUSES:
        raise ValueError(f'invalid request status: {status}')
    now = _dtm.now().astimezone().isoformat(timespec='seconds')
    with _conn_lock:
        conn = _get_conn()
        try:
            _ensure_request_schema(conn)
            conn.execute(
                """UPDATE model_requests
                   SET status = ?, error = ?, finished_at = ?
                   WHERE id = ?""",
                (status, (error or '')[:1000], now, request_id),
            )
            conn.commit()
            row = conn.execute(
                "SELECT * FROM model_requests WHERE id = ?", (request_id,)
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()


def recover_stale_model_requests(stale_after_seconds=600):
    """把进程重启后残留的 pending 请求标记为 unknown。

    契约（P06/S5）：外部调用是否发生/是否计费无法确认时，记录「未知」而不是
    永久 pending，也不是假装成功；重试必须新增一条请求记录。
    """
    from datetime import datetime as _dtm
    from datetime import timedelta as _td

    cutoff = (_dtm.now().astimezone() - _td(seconds=stale_after_seconds)).isoformat(timespec='seconds')
    now = _dtm.now().astimezone().isoformat(timespec='seconds')
    with _conn_lock:
        conn = _get_conn()
        try:
            _ensure_request_schema(conn)
            cur = conn.execute(
                """UPDATE model_requests
                   SET status = 'unknown',
                       error = COALESCE(NULLIF(error, ''), 'recovered_after_restart'),
                       finished_at = ?
                   WHERE status = 'pending' AND started_at <= ?""",
                (now, cutoff),
            )
            conn.commit()
            return cur.rowcount or 0
        finally:
            conn.close()


# ── PDF 任务账本（R-61）──────────────────────────────────────────────────
# 契约：任务身份要能跨进程重启被认出；进程确认退出时仍在跑的任务标记
# interrupted（不是「消失得只剩 404」）；临时文件只清自己那一次的。
_JOB_SCHEMA = (
    """
    CREATE TABLE IF NOT EXISTS pdf_jobs (
        job_id TEXT PRIMARY KEY,
        chart_id TEXT,
        status TEXT NOT NULL DEFAULT 'processing',
        error TEXT,
        filename TEXT,
        created_at TEXT,
        finished_at TEXT
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_pdf_jobs_status ON pdf_jobs(status, created_at)",
)

PDF_JOB_STATUSES = ('processing', 'done', 'error', 'interrupted')


def _ensure_job_schema(conn):
    for stmt in _JOB_SCHEMA:
        conn.execute(stmt)


def _now_iso():
    from datetime import datetime as _dtm
    return _dtm.now().astimezone().isoformat(timespec='seconds')


def start_pdf_job(job_id, chart_id=None):
    with _conn_lock:
        conn = _get_conn()
        try:
            _ensure_job_schema(conn)
            conn.execute(
                """INSERT OR REPLACE INTO pdf_jobs
                   (job_id, chart_id, status, error, filename, created_at, finished_at)
                   VALUES (?, ?, 'processing', NULL, NULL, ?, NULL)""",
                (job_id, chart_id, _now_iso()),
            )
            conn.commit()
            return job_id
        finally:
            conn.close()


def finish_pdf_job(job_id, status, error=None, filename=None):
    if status not in PDF_JOB_STATUSES:
        raise ValueError(f'unknown pdf job status: {status!r}')
    with _conn_lock:
        conn = _get_conn()
        try:
            _ensure_job_schema(conn)
            conn.execute(
                """UPDATE pdf_jobs
                   SET status = ?, error = ?, filename = ?, finished_at = ?
                   WHERE job_id = ?""",
                (status, (error or None), filename, _now_iso(), job_id),
            )
            conn.commit()
            return True
        finally:
            conn.close()


def get_pdf_job(job_id):
    with _conn_lock:
        conn = _get_conn()
        try:
            _ensure_job_schema(conn)
            row = conn.execute("SELECT * FROM pdf_jobs WHERE job_id = ?", (job_id,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()


def interrupt_active_pdf_jobs(reason='interrupted'):
    """把仍在 processing 的任务标记 interrupted（进程确认退出或重启恢复）。"""
    with _conn_lock:
        conn = _get_conn()
        try:
            _ensure_job_schema(conn)
            cur = conn.execute(
                """UPDATE pdf_jobs
                   SET status = 'interrupted',
                       error = COALESCE(NULLIF(error, ''), ?),
                       finished_at = ?
                   WHERE status = 'processing'""",
                (reason, _now_iso()),
            )
            conn.commit()
            return cur.rowcount or 0
        finally:
            conn.close()


def list_model_requests(chart_id=None, status=None, limit=100):
    with _conn_lock:
        conn = _get_conn()
        try:
            _ensure_request_schema(conn)
            sql = "SELECT * FROM model_requests"
            clauses, params = [], []
            if chart_id:
                clauses.append("chart_id = ?")
                params.append(chart_id)
            if status:
                clauses.append("status = ?")
                params.append(status)
            if clauses:
                sql += " WHERE " + " AND ".join(clauses)
            sql += " ORDER BY started_at DESC, rowid DESC LIMIT ?"
            params.append(int(limit))
            rows = conn.execute(sql, tuple(params)).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()


# ============================================================
# Backup / restore / export（P10：资料可迁移、可恢复）
# ============================================================

def backup_to(target_path: str) -> dict:
    """Create a consistent copy of the database at `target_path`.

    使用 sqlite3 的 backup API：WAL 模式下也能得到一致快照，
    不依赖 `cp` 的时序（P10 备份恢复验收）。
    """
    target = os.path.abspath(target_path)
    os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
    src = sqlite3.connect(DB_PATH, timeout=30.0)
    try:
        dst = sqlite3.connect(target)
        try:
            src.backup(dst)
        finally:
            dst.close()
    finally:
        src.close()
    with open(target, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    audit_log('backup_created', 'db', None,
              {'bytes': os.path.getsize(target), 'sha256': sha})
    return {"path": target, "bytes": os.path.getsize(target), "sha256": sha}


def _reserve_pre_restore_path() -> str:
    """为本次恢复分配一个当前不存在的回退副本路径（e477）。

    旧实现在同一秒内的两次恢复会算出同一个 `<DB>.pre-restore-<epoch>` 文件名，
    第二次 `backup_to` 直接把第一次的回退副本覆盖掉——第一次恢复的回退数据就没了。
    这里用 `O_CREAT|O_EXCL` 原子占位：占不到就换 `-<n>` 后缀，直到拿到唯一路径。
    """
    base = f"{DB_PATH}.pre-restore-{int(time.time())}"
    for attempt in range(1000):
        candidate = base if attempt == 0 else f"{base}-{attempt}"
        try:
            fd = os.open(candidate, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            continue
        os.close(fd)
        return candidate
    raise RuntimeError(f"无法为回退副本分配唯一路径：{base}")


def restore_from(source_path: str) -> dict:
    """Restore the database from `source_path`.

    安全顺序：先校验源库可读（integrity_check），再把当前库备份到
    `<DB_PATH>.pre-restore-<ts>[-<n>]`（同名已存在时递增后缀，不复用别人的副本），
    然后把源库写进同目录的临时文件并 `os.replace` 原子换入（R-39：旧实现直接
    `backup` 到活动库，中途失败会留下半覆盖的库）。失败时当前库保持原样。
    """
    source = os.path.abspath(source_path)
    if not os.path.isfile(source):
        raise FileNotFoundError(f"backup file not found: {source}")
    try:
        probe = sqlite3.connect(source)
    except sqlite3.DatabaseError as exc:
        raise ValueError(f"not a readable sqlite database: {exc}") from exc
    try:
        try:
            integrity = probe.execute("PRAGMA integrity_check").fetchone()[0]
        except sqlite3.DatabaseError as exc:
            raise ValueError(f"not a readable sqlite database: {exc}") from exc
        tables = {r[0] for r in probe.execute(
            "SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
    finally:
        probe.close()
    if integrity != "ok":
        raise ValueError(f"backup integrity_check failed: {integrity}")
    missing = {"charts", "chat_history", "reports"} - tables
    if missing:
        raise ValueError(f"backup missing required tables: {sorted(missing)}")
    pre = _reserve_pre_restore_path()
    try:
        backup_to(pre)
    except BaseException:
        # 占位文件还没写进有效快照：删掉，别留下 0 字节的假副本
        try:
            if os.path.exists(pre) and os.path.getsize(pre) == 0:
                os.unlink(pre)
        except OSError:
            pass
        raise
    # R-39：先写同目录临时库，成功后再原子换入。直接 backup 到活动库时，
    # 写入中途失败会让当前库停在「删了一部分、没写完」的状态。
    staging = f"{DB_PATH}.restore-staging-{os.getpid()}-{int(time.time() * 1000)}"
    src = sqlite3.connect(source, timeout=30.0)
    try:
        dst = sqlite3.connect(staging, timeout=30.0)
        try:
            src.backup(dst)
        finally:
            dst.close()
    except BaseException:
        try:
            if os.path.exists(staging):
                os.unlink(staging)
        except OSError:
            pass
        raise
    finally:
        src.close()
    # R-73：活动库在 Windows 上可能仍有短生命周期连接尚未释放 WAL/主库句柄；
    # 删旧 -wal/-shm 与原子替换做有界重试，避免短暂文件锁导致恢复中断。
    def _retry_fs(op, retries=5, delay=0.1):
        last_exc = None
        for attempt in range(retries):
            try:
                op()
                return
            except PermissionError as exc:
                last_exc = exc
                gc.collect()
                if attempt < retries - 1:
                    time.sleep(delay)
        raise last_exc

    try:
        for suffix in ("-wal", "-shm"):
            stale = f"{DB_PATH}{suffix}"
            def _rm(p=stale):
                try:
                    os.unlink(p)
                except FileNotFoundError:
                    pass
            _retry_fs(_rm)
        _retry_fs(lambda: os.replace(staging, DB_PATH))
    except PermissionError as exc:
        try:
            if os.path.exists(staging):
                os.unlink(staging)
        except OSError:
            pass
        raise RuntimeError(
            f"数据库文件正被占用，无法完成恢复（{DB_PATH}）：{exc}。请关闭其他访问该数据库的进程后重试。"
        ) from exc
    try:
        audit_log('restore_done', 'db', None, {'restored_from': source})
    except sqlite3.Error:
        # 旧备份可能没有 audit_log 表：恢复本身不受影响
        pass
    return {"restored_from": source, "pre_restore_backup": pre}


def export_chart_bundle(chart_id: str) -> dict:
    """Export the chart, all archives, chat messages and cached reports (P10)."""
    chart = get_chart(chart_id)
    if not chart:
        raise KeyError(f"chart not found: {chart_id}")
    return {
        "export_version": 1,
        "exported_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "chart": chart,
        "archives": list_chart_archives(chart_id, limit=None),
        "chat_history": get_chat_history(chart_id, limit=None),
        "reports": get_reports(chart_id),
    }


# Auto-initialize on import
init_db()
