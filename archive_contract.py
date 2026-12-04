#!/usr/bin/env python3
"""分析档案状态机与发布校验。

契约见 docs/superpowers/specs/2026-10-21-analysis-archive-revision-contract.md §0/§5：
- candidate → validated → published 是唯一发布路径；
- failed / rejected 不得直接转 validated，重试必须创建新候选；
- legacy_unvalidated（历史调用日志迁移而来）只能 retired 或重新生成新档案，不得直迁 published；
- published 只能转 superseded / retired，历史版本只读保留。
"""
from __future__ import annotations

ARCHIVE_STATES = (
    'candidate',
    'validated',
    'published',
    'superseded',
    'failed',
    'legacy_unvalidated',
    'retired',
)

_TRANSITIONS = {
    'candidate': frozenset({'validated', 'failed'}),
    'validated': frozenset({'published', 'failed', 'superseded'}),
    'published': frozenset({'superseded', 'retired'}),
    'superseded': frozenset({'retired'}),
    'failed': frozenset(),
    'legacy_unvalidated': frozenset({'retired'}),
    'retired': frozenset(),
}

PUBLISHED = 'published'
PENDING = 'candidate'

_LIFECYCLE_ORDER = {
    'candidate': 0,
    'validated': 1,
    'published': 2,
    'superseded': 3,
    'retired': 4,
}


class ArchiveTransitionError(ValueError):
    """非法状态迁移。"""


def can_transition(source: str, target: str) -> bool:
    return target in _TRANSITIONS.get(source, frozenset())


def validate_transition(source: str, target: str) -> None:
    if source not in ARCHIVE_STATES:
        raise ArchiveTransitionError(f'unknown archive state: {source!r}')
    if target not in ARCHIVE_STATES:
        raise ArchiveTransitionError(f'unknown archive state: {target!r}')
    if not can_transition(source, target):
        raise ArchiveTransitionError(f'illegal archive transition: {source} -> {target}')


def assert_publishable(archive: dict, *, requires_evidence: bool = True) -> None:
    """发布前置：状态必须 validated，结构化结论与证据不得为空。"""
    status = (archive or {}).get('status')
    if status != 'validated':
        raise ArchiveTransitionError(f'archive must be validated before publish, got {status!r}')
    structured = archive.get('structured_json') or {}
    if not isinstance(structured, dict) or not structured:
        raise ArchiveTransitionError('archive has no structured conclusions')
    evidence = archive.get('evidence_json') or []
    if requires_evidence and not (isinstance(evidence, list) and evidence):
        raise ArchiveTransitionError('archive has no evidence records')
    narrative = (archive.get('narrative_text') or '').strip()
    if not narrative:
        raise ArchiveTransitionError('archive has no narrative text')
    validated_by = (archive.get('validated_by') or '').strip()
    if not validated_by:
        raise ArchiveTransitionError('archive must record validated_by')
