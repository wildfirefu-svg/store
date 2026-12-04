#!/usr/bin/env python3
"""分析档案状态机与条件身份的单元测试（P04 契约）。"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import analysis_conditions as ac
import archive_contract as contract


def _factors(**overrides):
    base = dict(
        chart={'birth_info': {'year': 1993, 'month': 7, 'day': 15, 'hour': 14,
                              'minute': 0, 'gender': 'male', 'location': 'Beijing'},
               'true_solar_info': {'time_basis': 'civil', 'method': 'longitude_correction'}},
        chart_id='abc123',
        question='请分析我的财运',
        topic='wealth',
        analysis_type='chat',
        prompt_version='srp_v1',
        reasoning_mode='normal',
        memory_mode='none',
        provider='deepseek',
        model='deepseek-chat',
        kb_version='bazi_kb:release',
        evidence_hash='evhash',
        conversation_summary=None,
    )
    base.update(overrides)
    return ac.build_condition_factors(**base)


def test_same_inputs_same_key():
    assert ac.compute_condition_key(_factors()) == ac.compute_condition_key(_factors())


def test_question_whitespace_and_synonyms_normalized():
    a = ac.compute_condition_key(_factors(question='请分析我的财运'))
    b = ac.compute_condition_key(_factors(question='  请分析我的  发财  '))
    assert a == b


def test_chart_content_changes_key():
    base = dict(
        chart={'birth_info': {'year': 1993, 'month': 7, 'day': 15, 'hour': 14,
                              'minute': 0, 'gender': 'male', 'location': 'Beijing'},
               'true_solar_info': {'time_basis': 'civil', 'method': 'longitude_correction'}},
        chart_id='abc123', question='请分析我的财运', topic='wealth', analysis_type='chat',
        prompt_version='srp_v1', reasoning_mode='normal', memory_mode='none',
        provider='deepseek', model='deepseek-chat', kb_version='bazi_kb:release',
        evidence_hash='evhash', conversation_summary=None,
    )
    changed = dict(base)
    changed['chart'] = dict(base['chart'])
    changed['chart']['wuxing_stats'] = {'金': 1}
    assert ac.compute_condition_key(ac.build_condition_factors(**changed)) != \
        ac.compute_condition_key(ac.build_condition_factors(**base))


def test_model_change_changes_key():
    assert ac.compute_condition_key(_factors(model='other-model')) != ac.compute_condition_key(_factors())


def test_fact_set_hash_changes_key():
    assert ac.compute_condition_key(_factors(fact_set_hash='f1')) != ac.compute_condition_key(_factors())


def test_condition_factors_have_contract_groups():
    groups = _factors()
    for name in ('A_birth', 'B_calc_profile', 'C_chart_content', 'D_knowledge',
                 'E_prompt_model', 'F_memory', 'G_request', 'H_facts'):
        assert name in groups


def test_legal_transitions():
    contract.validate_transition('candidate', 'validated')
    contract.validate_transition('validated', 'published')
    contract.validate_transition('published', 'superseded')
    contract.validate_transition('superseded', 'retired')
    # 并发发布竞态：落败的 validated 候选被胜利版本取代
    contract.validate_transition('validated', 'superseded')
    assert contract.can_transition('published', 'retired')


@pytest.mark.parametrize('source,target', [
    ('legacy_unvalidated', 'published'),
    ('legacy_unvalidated', 'validated'),
    ('failed', 'validated'),
    ('failed', 'published'),
    ('candidate', 'published'),
    ('published', 'candidate'),
    ('retired', 'published'),
])
def test_illegal_transitions_rejected(source, target):
    with pytest.raises(contract.ArchiveTransitionError):
        contract.validate_transition(source, target)


def test_publish_requires_validation_first():
    with pytest.raises(contract.ArchiveTransitionError):
        contract.assert_publishable({'status': 'candidate'})


def test_publish_requires_structured_evidence_narrative():
    good = {
        'status': 'validated',
        'structured_json': {'judgments': [{'conclusion': '身旺'}]},
        'evidence_json': [{'kind': 'local_rule', 'evidence': ['日主占比']}],
        'narrative_text': '报告正文',
        'validated_by': 'rules-v1',
    }
    contract.assert_publishable(good)
    for key in ('structured_json', 'evidence_json', 'narrative_text', 'validated_by'):
        broken = dict(good)
        broken[key] = {} if key == 'structured_json' else ([] if key == 'evidence_json' else '')
        with pytest.raises(contract.ArchiveTransitionError):
            contract.assert_publishable(broken)


def test_scope_matching():
    assert ac.scope_matches('base', 'chat', 'sihechu', 'wealth')
    assert ac.scope_matches('chat', 'chat', 'wealth', 'wealth')
    assert not ac.scope_matches('chat', 'chat', 'wealth', 'marriage')
