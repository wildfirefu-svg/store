#!/usr/bin/env python3
"""分析条件身份：把一次分析的完整输入收束为一个可复用的 condition_key。

契约见 docs/superpowers/specs/2026-10-21-analysis-archive-revision-contract.md §3。
规则：任一因子变化都必须得到新 key；相同 key 必须复用同一份已发布档案。
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata

# T1/T2（r193 裁定 §2-6）：验证策略版本属于分析条件；策略升级必须产生新身份。
from analysis_validator import VALIDATION_STRATEGY_VERSION

ANALYSIS_TYPE_BASE = 'base'
ANALYSIS_TYPE_PERIOD = 'period'
ANALYSIS_TYPE_EVENT = 'event'
ANALYSIS_TYPE_CHAT = 'chat'

# 计算口径：后端与规则版本变化必须改变身份（D01 统一 iztro_py 后端）
CALC_PROFILE = 'iztro-py-0.3.5|zi-hour-23:00|jie-qi-table-1899-2101'

_WHITESPACE_RE = re.compile(r'\s+')
_CJK_SPACE_RE = re.compile(r'(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])')

# 同义归一：仅关键词级替换，不做语义改写（契约 §3.2）
_SYNONYM_GROUPS = (
    ('发财', '财运'),
    ('赚钱', '财运'),
    ('求财', '财运'),
    ('破财', '财运'),
    ('感情', '婚姻'),
    ('结婚', '婚姻'),
    ('恋爱', '婚姻'),
    ('桃花', '婚姻'),
    ('工作', '事业'),
    ('官运', '事业'),
    ('升职', '事业'),
    ('跳槽', '事业'),
    ('身体', '健康'),
    ('疾病', '健康'),
    ('取名', '姓名'),
    ('改名', '姓名'),
)


def canonical_json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def normalize_question(question: str) -> str:
    text = unicodedata.normalize('NFC', question or '')
    text = _WHITESPACE_RE.sub(' ', text).strip()
    # 中文句内的空白不承载语义：折叠后去掉夹在汉字之间的空格
    text = _CJK_SPACE_RE.sub('', text)
    for source, target in _SYNONYM_GROUPS:
        text = text.replace(source, target)
    return text


def normalize_location(location: str) -> str:
    return unicodedata.normalize('NFC', location or '').strip().lower()


def chart_content_hash(chart: dict) -> str:
    return sha256_hex(canonical_json(chart or {}))


def build_condition_factors(
    *,
    chart: dict,
    chart_id: str,
    question: str,
    topic: str,
    analysis_type: str,
    prompt_version: str,
    reasoning_mode: str,
    memory_mode: str,
    provider: str | None,
    model: str | None,
    kb_version: str | None,
    evidence_hash: str | None,
    knowledge_query: str | None = None,
    retrieval_state: str | None = None,
    conversation_summary: str | None,
    period: str | None = None,
    fact_set_hash: str = '',
) -> dict:
    """按契约 §3.1 的 A-H 因子分组返回明文因子表（入哈希前先规范化）。"""
    birth = dict(chart.get('birth_info') or {})
    true_solar = chart.get('true_solar_info') or {}
    factors = {
        'A_birth': {
            'year': birth.get('year'),
            'month': birth.get('month'),
            'day': birth.get('day'),
            'hour': birth.get('hour'),
            'minute': birth.get('minute'),
            'gender': birth.get('gender'),
            'location': normalize_location(str(birth.get('location') or '')),
        },
        'B_calc_profile': {
            'profile': CALC_PROFILE,
            'time_basis': true_solar.get('time_basis'),
            'solar_correction_method': true_solar.get('method'),
        },
        'C_chart_content': {'chart_sha256': chart_content_hash(chart)},
        'D_knowledge': {
            'kb_version': kb_version or 'none',
            'query': normalize_question(knowledge_query) if knowledge_query else 'none',
            'evidence_sha256': evidence_hash or 'none',
            'retrieval_state': retrieval_state or 'none',
        },
        'E_prompt_model': {
            'prompt_version': prompt_version,
            'reasoning_mode': reasoning_mode,
            'provider': provider or 'none',
            'model': model or 'none',
            'validation_strategy': VALIDATION_STRATEGY_VERSION,
        },
        'F_memory': {
            'memory_mode': memory_mode,
            'summary_sha256': sha256_hex(conversation_summary) if conversation_summary else 'none',
        },
        'G_request': {
            'topic': topic,
            'analysis_type': analysis_type,
            'period': period or 'none',
            'question': normalize_question(question),
        },
        'H_facts': {'fact_set_hash': fact_set_hash or 'none'},
    }
    return factors


def compute_condition_key(factors: dict) -> str:
    """条件身份 = 因子表的规范化 JSON 哈希。"""
    return sha256_hex(canonical_json(factors))


def apply_validation_strategy(factors: dict, version: str = VALIDATION_STRATEGY_VERSION) -> dict:
    """把当前验证策略版本写进已有因子表（修订路径复用基础身份时必须升级身份）。"""

    updated = json.loads(json.dumps(factors or {}))
    updated.setdefault('E_prompt_model', {})['validation_strategy'] = version
    return updated


CLASSIC_SUPPLY_FACTOR = 'classic_supply'


def apply_classic_supply(factors: dict, token: str = '') -> dict:
    """把四书供给身份写进 D_knowledge 因子。

    空令牌（开关关）原样返回传入的表，不做拷贝：关态的因子表必须与引入四书
    之前逐字节相同，否则既有档案键会整体失效（ADJ-20261130-002 的键隔离要求
    由「关态不含该键」实现，而不是写入一个 `none`）。
    """
    if not token:
        return factors
    updated = json.loads(json.dumps(factors or {}))
    knowledge = dict(updated.get('D_knowledge') or {})
    knowledge[CLASSIC_SUPPLY_FACTOR] = token
    updated['D_knowledge'] = knowledge
    return updated


def scope_matches(published_type: str, requested_type: str, published_topic: str, requested_topic: str) -> bool:
    """base 档案服务所有聊天追问；period/event 档案只服务同类型同主题。"""
    if published_type == ANALYSIS_TYPE_BASE and requested_type in (ANALYSIS_TYPE_BASE, ANALYSIS_TYPE_CHAT):
        return True
    return published_type == requested_type and published_topic == requested_topic
