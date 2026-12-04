# R-17 增量去重方案（方案 B：完整载荷 hash 精确去重 + 逐次 attempt 审计）

> 依据：`2026-11-02-codex-r181-adjudication.md` §4（选 B；不按 condition_key/正文 hash 合并；不删改历史；先给增量 schema + 读取兼容方案，隔离库验证事务/并发/中断；本轮不执行生产迁移；不得宣称库体积恒定）。
> 状态：**设计 + 隔离库原型验证（未改产品代码、未迁移生产数据）**。产品落地须另行具名批准。

## 1. 问题与现状

- 现状：`api_server._publish_archive`（api_server.py:1895）在校验前调用 `data_store.save_archive_candidate`（data_store.py:1429-1480）把完整 `structured_json/evidence_json/narrative_text` 写进 `analysis_archives` 行；校验失败后该行 `transition_archive(..., 'failed')`（api_server.py:1912-1915 / 1935）。
- 结果：每次失败尝试都新增一行大字段（e190 实测 3 次=3 行、正文保留；e191 该 fixture 单行≈43 KB）。
- 约束：已发布/superseded/retired 行、引用、导出、审计一律不删改；历史失败行保持原样。

## 2. 增量 schema（新增表 + 视图；不改历史行）

```sql
-- 完整规范化载荷快照：同一 payload_hash 只存一份，不可变
CREATE TABLE IF NOT EXISTS archive_failure_snapshots (
    id              TEXT PRIMARY KEY,          -- fsnap_<hash 前 16>
    payload_hash    TEXT NOT NULL UNIQUE,      -- sha256(规范化完整载荷)
    condition_key   TEXT NOT NULL,
    condition_factors TEXT NOT NULL DEFAULT '{}',
    analysis_type   TEXT NOT NULL DEFAULT 'chat',
    topic           TEXT NOT NULL DEFAULT '',
    period          TEXT,
    chart_version   INTEGER NOT NULL DEFAULT 1,
    structured_json TEXT NOT NULL DEFAULT '{}',
    evidence_json   TEXT NOT NULL DEFAULT '[]',
    narrative_text  TEXT NOT NULL DEFAULT '',
    created_at      TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);

-- 逐次尝试元数据：每次失败一行（不参与去重 hash）
CREATE TABLE IF NOT EXISTS archive_failure_attempts (
    attempt_id        TEXT PRIMARY KEY,
    snapshot_id       TEXT NOT NULL,           -- FK archive_failure_snapshots.id
    archive_id        TEXT,                    -- 本次尝试对应的 analysis_archives 行（可空）
    attempted_at      TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    failure_reason    TEXT NOT NULL DEFAULT '',
    request_version   TEXT NOT NULL DEFAULT '',
    validator_version TEXT NOT NULL DEFAULT '',
    actor             TEXT NOT NULL DEFAULT 'validator'
);

CREATE INDEX IF NOT EXISTS idx_failure_snapshot_condition
    ON archive_failure_snapshots(condition_key);
CREATE INDEX IF NOT EXISTS idx_failure_attempt_snapshot
    ON archive_failure_attempts(snapshot_id);
CREATE INDEX IF NOT EXISTS idx_failure_attempt_archive
    ON archive_failure_attempts(archive_id);
```

**读取兼容视图**（只读；历史行本身不动）：

```sql
CREATE VIEW IF NOT EXISTS v_analysis_archives_effective AS
SELECT a.id, a.chart_id, a.chart_version, a.condition_key, a.condition_factors,
       a.analysis_type, a.topic, a.period, a.status,
       COALESCE(NULLIF(a.structured_json, '{}'), s.structured_json, '{}') AS structured_json,
       CASE WHEN a.evidence_json IN ('', '[]') THEN COALESCE(s.evidence_json, '[]') ELSE a.evidence_json END AS evidence_json,
       CASE WHEN a.narrative_text = '' THEN COALESCE(s.narrative_text, '') ELSE a.narrative_text END AS narrative_text,
       a.supersedes_id, a.revision_reason, a.validated_by, a.created_at, a.published_at,
       at.attempt_id, at.failure_reason, at.request_version, at.validator_version
FROM analysis_archives a
LEFT JOIN archive_failure_attempts at ON at.archive_id = a.id
LEFT JOIN archive_failure_snapshots s ON s.id = at.snapshot_id;
```

写入路径（单事务）：

1. 校验失败时，计算 `payload_hash`（§3），`INSERT ... ON CONFLICT(payload_hash) DO NOTHING` 写快照；
2. 插入 `analysis_archives` **薄行**（status='failed'，结构化/证据/正文留空，保留 id/condition/version/时间身份）；
3. 插入 `archive_failure_attempts`（attempt_id、snapshot_id、archive_id、落败原因、request_version、validator_version、时间）；
4. 写 `archive_events` `candidate→failed`；
5. 同一事务提交；任一步失败整体回滚（中断不留半成品）。

读路径改造（产品落地时）：`data_store.get_archive` / `list_chart_archives` / 导出与页面读取统一走 `v_analysis_archives_effective`；`transition_archive` 对 failed 行只改状态与事件，不重复写大字段。全仓直接 `SELECT ... FROM analysis_archives` 的调用点须逐处核对（原型脚本输出待核对清单）。

## 3. 规范化 payload hash 定义

```python
payload = {
    'condition_key': condition_key,
    'condition_factors': json.loads(condition_factors) if isinstance(..., str) else ...,
    'analysis_type': analysis_type, 'topic': topic, 'period': period,
    'chart_version': int(chart_version),
    'structured_json': json.loads(structured_json) ...,
    'evidence_json': json.loads(evidence_json) ...,
    'narrative_text': narrative_text,
}
payload_hash = sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True,
                                 separators=(',', ':')).encode('utf-8')).hexdigest()
```

- 逐次元数据（archive_id、时间、失败原因、request_version、validator_version）**不进 hash**，否则相同内容无法去重。
- 不按 condition_key 合并：同条件不同正文/证据 → hash 不同 → 各自快照。
- 不做正文 hash 单项合并：避免不同证据/结构化字段被误并。

## 4. 隔离库验证（原型脚本）

脚本：`evidence/e237-r17-prototype.py`（纯 `sqlite3`，不 import 产品模块，不触碰 `bazi_data.db`），输出 `evidence/e237-r17-validation.json`。验证项：

| # | 验证 | 断言 |
| --- | --- | --- |
| 1 | 同载荷两次 | snapshots=1、attempts=2、两行 failed 身份不同 |
| 2 | 读兼容 | 视图对两行都返回完整 narrative/structured/evidence |
| 3 | 同条件不同正文 | snapshots=2（不得合并） |
| 4 | 同条件不同 evidence | snapshots=2（不得按正文合并） |
| 5 | 8 线程并发同载荷 | snapshots=1、attempts=8、无丢写 |
| 6 | 中断（未提交事务被杀/回滚） | 无残留 snapshot/attempt/archive 行 |
| 7 | 历史行不动 | 预置 legacy failed 行逐字段不变，视图可读 |
| 8 | 状态隔离 | published/superseded/retired 行数、内容不变 |
| 9 | 增长曲线 | 重复同载荷 1/5/20/40/60 次 vs 全不同载荷的字节增长（报告两条曲线，不宣称恒定） |

## 5. 明确不做（本轮）

- 不执行生产迁移、不建生产表、不清残、不 VACUUM、不 TTL、不删历史。
- 不修改 `data_store.py`/`api_server.py` 行为（原型仅隔离库）。
- 不把“去重”当作历史清理手段；历史失败行保持原样。

## 6. 待裁定/后续

- 产品落地需具名批准（含迁移窗口、`analysis_archives` 读取点替换清单、回滚方案）。
- attempt 粒度审计（每 attempt 一行）仍随尝试次数增长，只是每行不再含 43 KB 大字段；报告需同时给两条曲线。
