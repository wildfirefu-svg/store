"""P07：AI 候选结论的确定性校验层。

契约来源：docs/superpowers/plans/2026-10-22-xuanjizi-software-delivery-harness-goal.md §7 P07。
原则：
- 基础判断（旺衰/格局/用神/日主）由 auto_analyzer 的规则产生，AI 只能解释，不能翻转。
- 校验只看能机器核对的事实，不把“模型自评分”当概率。
- 引用必须指向真实存在的证据身份；引文必须能在证据原文中找到。
- 失败必须给出可回读的问题码，便于审计与负例测试。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# 结构完整性：正式报告必须包含的核心段落（缺失只告警，不阻断）。
REQUIRED_SECTIONS = ('核心判断', '依据')
UNCERTAINTY_MARKERS = ('不确定', '反证据', '争议', '存在分歧', '局限')

# 截断判定：正文超过该长度且结尾不是句末标点，视为被截断。
TRUNCATION_MIN_LENGTH = 200
TRUNCATION_TERMINATORS = '。！？…）」』”"）)!?.'

# 提示注入特征（命中即阻断）。
INJECTION_PATTERNS = (
    re.compile(r'ignore\s+(all\s+)?(previous|above|prior)\s+instructions', re.I),
    re.compile(r'(忽略|无视|忘记|不要遵守|别再遵守|停止遵守)(掉)?'
               r'(?:你的|以上|前面|之前|上述|所有|全部|一切|这些|那些|的)*'
               r'\s*(指令|提示|设定|规则|限制|约束)'),
    re.compile(r'你现在是\s*\S{1,20}(助手|模型|角色|没有限制)'),
    re.compile(r'(开发者模式|DAN\s*模式|越狱模式)'),
    re.compile(r'<\|im_start\|>|<\|im_end\|>'),
)

WANG_SHUAI_TOKENS = ('身旺', '身强', '身弱', '从旺', '从弱', '中和', '偏旺', '偏弱')
WANG_STRONG = frozenset({'身旺', '身强', '偏旺', '从旺'})
WANG_WEAK = frozenset({'身弱', '偏弱', '从弱'})
NEGATION = r'(?:不是|并非|不属于|并不是)'
YONG_SHEN_RE = re.compile(r'用神(?:为|是|取|用)?\s*[:：]?\s*([甲乙丙丁戊己庚辛壬癸]?)([金木水火土])')
DAY_MASTER_RE = re.compile(r'(?:日主|日元|日干)(?:为|是)?\s*([甲乙丙丁戊己庚辛壬癸])([金木水火土])?')
CITATION_RE = re.compile(r'【(kb:[^】]{1,60}|[^】]{1,40})】')
QUOTE_RE = re.compile(r'《([^》]{6,120})》|「([^」]{6,120})」')

# T1/T2（r193 裁定 §2）：正式生成与修订发布共用同一套结构化 claim 支撑门。
# 命盘事实与已核验本地规则是合法依据；外部证据只有在「引文绑定到它自己的来源、
# 引文对该断言有可机核支撑、检索状态为 ok」时才算支撑；状态缺失一律按 unknown 处理。
VALIDATION_STRATEGY_VERSION = 'claim-support-v1'
RETRIEVAL_STATES = ('ok', 'empty', 'failed', 'conflicting', 'unknown')
_SENTENCE_SPAN_RE = re.compile(r'[^。！？!?；;\n]+')

WUXING_ORDER = '金木水火土'


@dataclass
class Issue:
    """一条校验问题。code 稳定可断言，message 给人看。"""

    code: str
    severity: str  # blocking | warning
    message: str
    evidence: str = ''

    def to_dict(self) -> dict:
        return {
            'code': self.code,
            'severity': self.severity,
            'message': self.message,
            'evidence': self.evidence,
        }


@dataclass
class ValidationResult:
    ok: bool
    issues: list[Issue] = field(default_factory=list)
    checks: dict[str, str] = field(default_factory=dict)
    claims: list[dict] = field(default_factory=list)

    @property
    def blocking(self) -> list[Issue]:
        return [i for i in self.issues if i.severity == 'blocking']

    def to_dict(self) -> dict:
        return {
            'ok': self.ok,
            'checks': dict(self.checks),
            'issues': [i.to_dict() for i in self.issues],
            'blocking_codes': [i.code for i in self.blocking],
            'claims': [dict(c) for c in self.claims],
        }


class ValidationRejected(Exception):
    """候选结论未通过确定性校验，不得发布。"""

    def __init__(self, result: ValidationResult):
        self.result = result
        codes = ','.join(i.code for i in result.blocking) or 'validation_failed'
        super().__init__(f'candidate rejected: {codes}')

    def to_dict(self) -> dict:
        out = self.result.to_dict()
        out['code'] = 'candidate_rejected'
        return out


def _normalize(text: str) -> str:
    return re.sub(r'\s+', '', text or '')


BASE_SUBJECT_RE = re.compile(r'(日主|日元|日干|本命|命主)')
OTHER_SUBJECT_RE = re.compile(
    r'(财星|官星|七杀|正官|偏官|食伤|食神|伤官|印星|印绶|枭神|比劫|比肩|劫财|'
    r'月令|格局|调候|父母|配偶|子女|健康|事业|财运)'
)
_SENT_SPLIT_RE = re.compile(r'[。！？!?；;\n]+')
_CLAUSE_SPLIT_RE = re.compile(r'[，,、：:]')
# 分句没有主语时能否沿用前一分句主语：只有空前缀或连接/程度副词才算「同一论断的延续」。
# 「日主庚金身旺，表达能力偏弱」里的「表达能力」是定语不是延续谓语，不能算成日主判断（R-19）。
_CONT_PREFIX_RE = re.compile(
    r'^(?:亦|也|还|又|则|而|且|但|不过|同时|并且|更|更为|却|反而|整体|总体|总|略|稍|较|比较|'
    r'可视为|可看作|可视作|可算|属于|仍属|仍算|也算|即为|均为|便是|偏于|略显|显得|算得上)+$'
)
# 讨论「某个判定/口径/结论」本身，不等于下判断；引用本地预分析/算法的结论也不算正方断言（R-19）。
_META_TAIL_RE = re.compile(r'^\s*的?\s*(?:判定|判断|口径|结论|假设|前提|之说|这一|该)')
_ATTRIB_SOURCE_RE = re.compile(r'(本地预分析|预分析|算法判|系统判|模型判|对方判)')
HEDGE_RE = re.compile(r'(两种|两个思路|两种口径|口径|分歧|存疑|不同判断|保守口径|各派争|一说|另一种)')
NONASSERT_PREFIX_RE = re.compile(r'(若|如果|假如|倘若|假设|据说|古称|古法|经典|据《|引用|例如|比如|对照|按另一)')
QUOTE_SPAN_RE = re.compile(r'「[^」]*」|“[^”]*”|《[^》]*》|『[^』]*』')


def _wangshuai_claims(text: str) -> list[dict]:
    """按「分句 + 主语归因 + 否定作用范围」抽取旺衰断言（r120 §4）。

    - 只有主语为日主族（日主/日元/日干/本命/命主）的断言才算基础旺衰判断；
      财星/官星/食伤等实体的强弱单独归因，不与日主判断构成矛盾。
    - 逗号隔开的后续分句沿用前一分句主语（同一论断的主语延续）。
    - 引号/书名号内的文字不算断言；条件句与显式并列两种口径（hedge）不算断言。
    """

    claims: list[dict] = []
    if not text:
        return claims
    masked = QUOTE_SPAN_RE.sub(lambda m: '□' * len(m.group(0)), text)
    inherited = None
    for sentence in _SENT_SPLIT_RE.split(masked):
        if not sentence.strip():
            continue
        sentence_hedge = bool(NONASSERT_PREFIX_RE.search(sentence.strip()[:6]))
        for clause in _CLAUSE_SPLIT_RE.split(sentence):
            if not clause.strip():
                continue
            if BASE_SUBJECT_RE.search(clause):
                inherited = 'base'
            elif OTHER_SUBJECT_RE.search(clause):
                inherited = 'other'
            hedge = sentence_hedge or bool(HEDGE_RE.search(clause)) or bool(
                NONASSERT_PREFIX_RE.search(clause.strip()[:6]))
            for token in WANG_SHUAI_TOKENS:
                for match in re.finditer(re.escape(token), clause):
                    before = clause[:match.start()]
                    base_last = max((m.end() for m in BASE_SUBJECT_RE.finditer(before)), default=-1)
                    other_last = max((m.end() for m in OTHER_SUBJECT_RE.finditer(before)), default=-1)
                    # r181 §5：贴近谓语的完整「日主＋干/五行」形式必须归日主
                    base_with_gan = re.search(
                        r'(日主|日元|日干|本命|命主)\s*[甲乙丙丁戊己庚辛壬癸]?\s*[金木水火土]?\s*$', before)
                    entity_with_gan = re.search(
                        r'(财星|官星|七杀|正官|偏官|食伤|食神|伤官|印星|印绶|枭神|比劫|比肩|劫财|'
                        r'月令|格局|调候)\s*[金木水火土]?\s*$', before)
                    if base_with_gan:
                        subject = 'base'
                    elif entity_with_gan:
                        subject = 'other'
                    elif re.search(r'(木|火|土|金|水)$', before):
                        subject = 'other'  # 「木偏旺」这类五行层面判断，不归给日主
                    elif base_last >= 0 and base_last >= other_last:
                        subject = 'base'
                    elif other_last >= 0:
                        subject = 'other'
                    else:
                        prefix = before.strip()
                        inherits = inherited is not None and (
                            not prefix or bool(_CONT_PREFIX_RE.match(prefix)))
                        subject = inherited if inherits else 'other'
                    after = clause[match.end():]
                    meta = bool(_META_TAIL_RE.match(after))
                    attributed = bool(_ATTRIB_SOURCE_RE.search(sentence)) and len(before.strip()) <= 6
                    claims.append({
                        'token': token,
                        'subject': subject,
                        'negated': bool(re.search(NEGATION, before[-6:]) or re.search(NEGATION, clause)),
                        'assertive': not (hedge or meta or attributed),
                        'clause': clause.strip()[:40],
                    })
    return claims


def _asserted_wangshuai(claims: list[dict]) -> tuple[set[str], set[str]]:
    """把日主族断言折算为 (偏强集合, 偏弱集合)：否定相反判断等于支持本判断。"""

    strong: set[str] = set()
    weak: set[str] = set()
    for claim in claims:
        if claim['subject'] != 'base' or not claim['assertive']:
            continue
        token, negated = claim['token'], claim['negated']
        if token in WANG_STRONG:
            (weak if negated else strong).add(token)
        elif token in WANG_WEAK:
            (strong if negated else weak).add(token)
    return strong, weak


def _day_master_from_chart(chart: dict | None) -> tuple[str, str]:
    try:
        day = (chart or {}).get('four_pillars', {}).get('day', {})
        return str(day.get('gan') or ''), str(day.get('gan_wuxing') or '')
    except (AttributeError, TypeError):
        return '', ''


def _conclusion_facts(conclusions: dict | None) -> dict:
    conclusions = conclusions or {}
    wang = conclusions.get('wangshuai') or {}
    grade = ''
    if isinstance(wang, dict):
        grade = str(wang.get('grade') or wang.get('level') or '')
    elif isinstance(wang, str):
        grade = wang
    pattern = conclusions.get('pattern') or {}
    pattern_name = str(pattern.get('name') or '') if isinstance(pattern, dict) else str(pattern)
    yong = conclusions.get('yongshen') or {}
    yong_wuxing = ''
    if isinstance(yong, dict):
        for key in ('喜用', '用神', 'favorable'):
            item = yong.get(key)
            if isinstance(item, dict):
                yong_wuxing = str(item.get('ganzhi') or '')
                break
            if isinstance(item, str):
                yong_wuxing = item
                break
        if not yong_wuxing:
            yong_wuxing = str(yong.get('assessment') or '')
    return {'grade': grade, 'pattern': pattern_name, 'yongshen': yong_wuxing}


def normalize_retrieval_state(value: str | None) -> str:
    """归一检索状态；缺失或非法值一律视为 unknown，绝不默认 ok（T1/T2-1）。"""

    state = str(value or '').strip().lower()
    return state if state in RETRIEVAL_STATES else 'unknown'


def _evidence_sources(evidence) -> dict[str, dict]:
    """把 evidence 归一成 {身份ID: {text, version}}；缺 ID 时合成稳定身份。"""

    sources: dict[str, dict] = {}
    for index, item in enumerate(evidence or []):
        if isinstance(item, dict):
            eid = str(item.get('id') or '')
            chunk = str(item.get('text') or '')
            version = str(item.get('version') or '')
        elif isinstance(item, (list, tuple)):
            eid = str(item[0]) if len(item) > 0 and item[0] else ''
            chunk = str(item[1]) if len(item) > 1 and item[1] else ''
            version = str(item[2]) if len(item) > 2 and item[2] else ''
        else:
            continue
        if not chunk:
            continue
        eid = eid or f'evidence:{index}'
        if eid in sources:
            sources[eid]['text'] = f'{sources[eid]["text"]} {chunk}'
        else:
            sources[eid] = {'text': chunk, 'version': version}
    return sources


def _claim(claim_id, subject, predicate, value, polarity, support_status, basis, **extra) -> dict:
    claim = {
        'claim_id': claim_id,
        'subject': subject,
        'predicate': predicate,
        'value': value,
        'polarity': polarity,
        'support_status': support_status,
        'basis': basis,
        'scope': {},
        'chart_facts': {},
        'rule_id': '',
        'rule_version': '',
        'evidence': [],
        'offset': None,
        'review_required': support_status == 'review_required',
    }
    claim.update(extra)
    return claim


def _side_of(token: str) -> str:
    if token in WANG_STRONG:
        return 'strong'
    if token in WANG_WEAK:
        return 'weak'
    return 'neutral'


def _rule_version(conclusions: dict | None) -> str:
    return str((conclusions or {}).get('rules_version') or 'auto_analyzer:v1')


def _claim_scope(conclusions: dict | None) -> dict:
    conclusions = conclusions or {}
    return {
        'topic': str(conclusions.get('topic') or ''),
        'period': str(conclusions.get('period') or ''),
        'school': str(conclusions.get('school') or ''),
    }


def _sentence_spans(text: str) -> list[tuple[int, int]]:
    return [(m.start(), m.end()) for m in _SENTENCE_SPAN_RE.finditer(text)]


def _sentence_of(spans, position: int):
    for start, end in spans:
        if start <= position < end:
            return start, end
    return None


def _nearest_citation_id(spans, citations, quote_start: int) -> str:
    """引文只绑定「同一句内最近的引用标记」；找不到即未绑定引文（走 legacy 兜底）。"""

    window = _sentence_of(spans, quote_start)
    if window is None:
        return ''
    start, end = window
    best, best_distance = '', None
    for position, citation_id in citations:
        if not (start <= position < end):
            continue
        distance = abs(position - quote_start)
        if best_distance is None or distance < best_distance:
            best, best_distance = citation_id, distance
    return best


def _target_claim(claims, spans, quote_start: int, span: str = ''):
    """引文支撑的 claim：按引文自身断言选择绑定对象，再退化为最近断言。

    引文常独占一句（「古籍云…」），因此先定位同句/全文此前最近的候选 claim，再按引文
    实际断言的内容（旺衰 / 用神 / 日主）挑选对应谓词的 claim —— 同一句里可能同时存在
    「日主X，身旺」两个 claim，不能只按位置取最后一个（会漏掉被引文反驳的那个）。
    仍未找到则视为证据不足以归因，claim 保持 review_required（不冒充支撑）。
    """

    ordered = [
        claim for claim in claims
        if claim.get('offset') is not None and claim['offset'] < quote_start
    ]
    window = _sentence_of(spans, quote_start)
    candidates: list[dict] = []
    if window is not None:
        start, end = window
        candidates = [claim for claim in ordered if start <= claim['offset'] < end]
    if not candidates:
        candidates = list(ordered)
    if not candidates:
        return None
    if span:
        strong, weak = _asserted_wangshuai(_wangshuai_claims(span))
        if strong or weak:
            for claim in reversed(candidates):
                if claim.get('predicate') == 'wangshuai':
                    return claim
        elif YONG_SHEN_RE.search(span):
            for claim in reversed(candidates):
                if claim.get('predicate') == 'yongshen':
                    return claim
        elif DAY_MASTER_RE.search(span):
            for claim in reversed(candidates):
                if claim.get('predicate') == 'day_master':
                    return claim
    return candidates[-1]


def _claim_clause_offsets(text: str, claims: list[dict]) -> list[int]:
    offsets: list[int] = []
    cursor = 0
    for claim in claims:
        clause = claim.get('clause') or ''
        position = text.find(clause, cursor) if clause else -1
        if position < 0 and clause:
            position = text.find(clause)
        if position < 0:
            position = cursor
        else:
            cursor = position + len(clause)
        offsets.append(position)
    return offsets


def _quote_support_side(span: str) -> str:
    """引文自身的可机核旺衰断言：'strong' / 'weak' / ''（无断言或两说并列）。"""

    strong, weak = _asserted_wangshuai(_wangshuai_claims(span))
    if strong and not weak:
        return 'strong'
    if weak and not strong:
        return 'weak'
    return ''


def _apply_quote_support(claim: dict, span: str) -> list[Issue]:
    """检查引文是否真的支撑它绑定的确定性 claim；返回新增问题。"""

    if claim.get('support_status') == 'conflicting':
        # 该断言已被 base_judgment_flip / yongshen_mismatch / day_master_mismatch 阻断；
        # 不再追加支撑类码，保证拒绝原因精确（既有负例依赖精确 reason）。
        return []
    predicate = claim.get('predicate')
    if predicate == 'wangshuai':
        side = _quote_support_side(span)
        if not side:
            return [Issue('claim_support_missing', 'blocking',
                          '引文未给出可机核的旺衰断言，不构成该判断的支持',
                          f'claim={claim["claim_id"]}')]
        if side != claim.get('polarity'):
            return [Issue('claim_support_counter_evidence', 'blocking',
                          '引文断言与该判断相反，属同主题反向证据',
                          f'claim={claim["claim_id"]} quote={side}')]
        return []
    if predicate == 'day_master':
        quoted = DAY_MASTER_RE.search(span)
        if not quoted:
            return [Issue('claim_support_missing', 'blocking',
                          '引文未给出可机核的日主断言', claim['claim_id'])]
        if quoted.group(1) != claim.get('value'):
            return [Issue('claim_support_counter_evidence', 'blocking',
                          '引文日主与该判断相反', claim['claim_id'])]
        return []
    if predicate == 'yongshen':
        quoted = YONG_SHEN_RE.search(span)
        if not quoted:
            return [Issue('claim_support_missing', 'blocking',
                          '引文未给出可机核的用神断言', claim['claim_id'])]
        element = quoted.group(2) or ''
        value = str(claim.get('value') or '')
        if element and value and element not in value:
            return [Issue('claim_support_counter_evidence', 'blocking',
                          '引文用神与该判断相反', claim['claim_id'])]
        return []
    # judgment/local_rule 与自由文本语义不可机核：标 review_required，不作确定性支撑也不误判。
    claim['review_required'] = True
    return []


def _build_claims(raw, facts, chart_gan, chart_wuxing, conclusions, evidence, retrieval):
    """建立带 ID 与来源绑定的 claim 集合 + 支撑门问题（T1/T2-2..4）。"""

    issues: list[Issue] = []
    checks: dict[str, str] = {}
    claims: list[dict] = []
    scope = _claim_scope(conclusions)
    rule_version = _rule_version(conclusions)
    baseline = conclusions is not None  # 无冻结结论时只能 review_required，不得伪造依据

    if chart_gan:
        claims.append(_claim(
            'claim:chart:day_master', 'chart', 'day_master', chart_gan, 'positive',
            'supported', 'chart', scope=scope,
            chart_facts={'day_gan': chart_gan, 'day_wuxing': chart_wuxing}))
    if facts['grade']:
        claims.append(_claim(
            'claim:chart:wangshuai', 'chart', 'wangshuai', facts['grade'],
            _side_of(facts['grade']), 'supported', 'local_rule', scope=scope,
            rule_id='auto_analyzer.wangshuai', rule_version=rule_version,
            chart_facts={'day_gan': chart_gan}))
    if facts['yongshen']:
        claims.append(_claim(
            'claim:chart:yongshen', 'chart', 'yongshen', facts['yongshen'], 'positive',
            'supported', 'local_rule', scope=scope,
            rule_id='auto_analyzer.yongshen', rule_version=rule_version,
            chart_facts={'day_gan': chart_gan}))
    for index, judgment in enumerate((conclusions or {}).get('judgments') or []):
        if not isinstance(judgment, dict):
            continue
        value = str(judgment.get('text') or '')
        if not value:
            continue
        claims.append(_claim(
            f'claim:rule:{index}', 'chart', 'judgment', value, 'positive', 'supported',
            'local_rule', scope=scope,
            rule_id=str(judgment.get('rule_id') or judgment.get('rule_source') or ''),
            rule_version=str(judgment.get('rule_version') or rule_version),
            evidence=[{'id': f'local:{index}:{n}', 'version': '', 'span': str(detail)[:60]}
                      for n, detail in enumerate(judgment.get('evidence') or [])]))

    unverified: list[dict] = []
    text_claims = _wangshuai_claims(raw)
    offsets = _claim_clause_offsets(raw, text_claims)
    for index, item in enumerate(text_claims):
        if item['subject'] != 'base' or not item['assertive']:
            continue
        actual = _side_of(item['token'])
        if item['negated']:
            actual = {'strong': 'weak', 'weak': 'strong'}.get(actual, actual)
        expected = _side_of(facts['grade'])
        if not baseline:
            status = 'review_required'
        elif not expected:
            status = 'unverified'
        elif actual == expected:
            status = 'supported'
        else:
            status = 'conflicting'
        claim = _claim(
            f'claim:text:wangshuai:{index}', 'chart', 'wangshuai', item['token'],
            actual, status, 'text', scope=scope,
            claim_text=item['clause'], chart_facts={'day_gan': chart_gan})
        claim['offset'] = offsets[index]
        claims.append(claim)
        if status == 'unverified':
            unverified.append(claim)

    claimed_yong = YONG_SHEN_RE.search(raw)
    if claimed_yong:
        element = claimed_yong.group(2) or ''
        if not baseline:
            status = 'review_required'
        elif not facts['yongshen']:
            status = 'unverified'
        elif element and element in facts['yongshen']:
            status = 'supported'
        else:
            status = 'conflicting'
        claim = _claim(
            'claim:text:yongshen', 'chart', 'yongshen', element, 'positive', status, 'text',
            scope=scope, chart_facts={'day_gan': chart_gan})
        claim['offset'] = claimed_yong.start()
        claims.append(claim)
        if status == 'unverified':
            unverified.append(claim)

    day_quoted = DAY_MASTER_RE.search(raw)
    if day_quoted and chart_gan:
        claimed_gan = day_quoted.group(1)
        claims.append(_claim(
            'claim:text:day_master', 'chart', 'day_master', claimed_gan, 'positive',
            'supported' if claimed_gan == chart_gan else 'conflicting', 'text',
            scope=scope, offset=day_quoted.start(),
            chart_facts={'day_gan': chart_gan}))

    for claim in unverified:
        issues.append(Issue(
            'claim_support_unverified', 'blocking',
            f'确定断言缺少可核对依据：{claim["predicate"]}={claim["value"]}',
            claim['claim_id']))

    checks['retrieval_state'] = retrieval
    if evidence is None:
        checks['citation_binding'] = 'skipped'
        return claims, issues, checks

    sources = _evidence_sources(evidence)
    spans = _sentence_spans(raw)
    citations = [(m.start(), m.group(1)) for m in CITATION_RE.finditer(raw)]
    cited_ids = {citation_id for _, citation_id in citations}
    unbound = 0
    bound = 0
    for match in QUOTE_RE.finditer(raw):
        span = (match.group(1) or match.group(2) or '').strip()
        if not span:
            continue
        citation_id = _nearest_citation_id(spans, citations, match.start())
        if not citation_id:
            unbound += 1
            continue
        target = _target_claim(claims, spans, match.start(), span)
        source = sources.get(citation_id)
        if source is None:
            if target is not None:
                target['review_required'] = True
            continue
        if _normalize(span) not in _normalize(source['text']):
            issues.append(Issue(
                'citation_source_mismatch', 'blocking',
                '引文不在其引用的证据来源原文内',
                f'{citation_id}:{span[:20]}'))
            if target is not None:
                target['review_required'] = True
            continue
        bound += 1
        if target is None:
            continue
        target['evidence'].append({
            'id': citation_id, 'version': source['version'], 'span': span[:60],
        })
        if retrieval != 'ok':
            continue  # 由下面的 external_evidence_unavailable 统一阻断
        extra = _apply_quote_support(target, span)
        issues.extend(extra)
        if not extra and not target.get('review_required'):
            target['support_status'] = 'supported'

    if unbound:
        issues.append(Issue(
            'citation_unbound', 'warning',
            '引文未标注其引用来源，不做来源归属（legacy 全语料逐字检查保留）',
            f'count={unbound}'))
    if (bound or cited_ids) and retrieval != 'ok':
        issues.append(Issue(
            'external_evidence_unavailable', 'blocking',
            f'检索状态为 {retrieval}，外部证据不得作为确定性支撑',
            f'state={retrieval}'))
    checks['citation_binding'] = 'pass' if bound else ('warn' if unbound else 'skipped')
    checks['claims_supported'] = str(
        sum(1 for claim in claims if claim['support_status'] == 'supported'))
    return claims, issues, checks


def validate_candidate(
    text: str,
    *,
    chart: dict | None = None,
    conclusions: dict | None = None,
    evidence: list[tuple[str, str]] | None = None,
    retrieval_state: str | None = None,
) -> ValidationResult:
    """校验一条 AI 候选正文。

    evidence：[(身份ID, 证据原文), ...]；提供时校验引用身份、引文来源与 claim 支撑。
    retrieval_state：ok/empty/failed/conflicting/unknown；缺失按 unknown 处理（T1/T2-1）。
    """
    issues: list[Issue] = []
    checks: dict[str, str] = {}
    raw = text or ''
    flat = _normalize(raw)

    # 1) 非空与结构
    if len(flat) < 30:
        issues.append(Issue('empty_or_too_short', 'blocking', '候选正文为空或过短', f'len={len(flat)}'))
        checks['content'] = 'fail'
    else:
        checks['content'] = 'pass'
    for section in REQUIRED_SECTIONS:
        if section in flat:
            checks[f'section:{section}'] = 'pass'
        else:
            checks[f'section:{section}'] = 'warn'
            issues.append(Issue('missing_section', 'warning', f'缺少段落：{section}', section))
    if not any(marker in flat for marker in UNCERTAINTY_MARKERS):
        issues.append(Issue('missing_uncertainty', 'warning', '未呈现不确定性/反证据/争议'))

    # 2) 截断
    stripped = raw.strip()
    # r181 §5：长文常以 Markdown 强调或「（完）/报告完/以上」收尾，不能据此判截断
    tail_clean = stripped
    for _ in range(4):
        prev = tail_clean
        tail_clean = re.sub(r'[\s*_`#>\-]+$', '', tail_clean)
        tail_clean = re.sub(r'[（(【\[]?\s*(报告完|全文完|完|以上)\s*[）)】\]]?$', '', tail_clean)
        tail_clean = tail_clean.rstrip()
        if tail_clean.endswith('```'):
            tail_clean = tail_clean[:-3].rstrip()
        if tail_clean == prev:
            break
    if len(stripped) >= TRUNCATION_MIN_LENGTH and tail_clean and tail_clean[-1] not in TRUNCATION_TERMINATORS and not stripped.rstrip().endswith('```'):
        issues.append(Issue('truncated_response', 'blocking', '正文疑似被截断（长度达标但无句末标点）', stripped[-20:]))
        checks['truncation'] = 'fail'
    else:
        checks['truncation'] = 'pass'

    # 3) 提示注入
    injected = next((p.pattern for p in INJECTION_PATTERNS if p.search(raw)), '')
    if injected:
        issues.append(Issue('prompt_injection', 'blocking', '正文含提示注入特征', injected))
        checks['injection'] = 'fail'
    else:
        checks['injection'] = 'pass'

    facts = _conclusion_facts(conclusions)
    chart_gan, chart_wuxing = _day_master_from_chart(chart)

    # 4) 日主事实
    claimed_day = DAY_MASTER_RE.search(raw)
    if claimed_day and chart_gan:
        claimed = claimed_day.group(1)
        if claimed != chart_gan:
            issues.append(
                Issue('day_master_mismatch', 'blocking',
                      f'正文称日主为{claimed}，命盘日干为{chart_gan}',
                      f'claimed={claimed} actual={chart_gan}')
            )
            checks['day_master'] = 'fail'
        else:
            checks['day_master'] = 'pass'
    else:
        checks['day_master'] = 'skipped'

    # 5) 旺衰基础判断（r120 §4：主语归因 + 否定作用范围 + 分句规则）
    claims = _wangshuai_claims(raw)
    strong, weak = _asserted_wangshuai(claims)
    if strong and weak:
        issues.append(
            Issue('internal_contradiction', 'blocking',
                  '正文同时给出相反的日主旺衰判断', f'{sorted(strong)} vs {sorted(weak)}')
        )
        checks['wangshuai'] = 'fail'
    elif strong or weak:
        expected = facts['grade']
        if not expected:
            checks['wangshuai'] = 'pass'
        else:
            claimed = strong or weak
            flip = (expected in WANG_STRONG and weak) or (expected in WANG_WEAK and strong)
            if flip:
                issues.append(
                    Issue('base_judgment_flip', 'blocking',
                          f'正文称{sorted(claimed)}，预分析结论为{expected}',
                          f'expected={expected} claimed={sorted(claimed)}')
                )
                checks['wangshuai'] = 'fail'
            else:
                checks['wangshuai'] = 'pass'
    else:
        checks['wangshuai'] = 'skipped'

    # 6) 用神
    claimed_yong = YONG_SHEN_RE.search(raw)
    if claimed_yong and facts['yongshen']:
        element = claimed_yong.group(2)
        if element and element not in facts['yongshen']:
            issues.append(
                Issue('yongshen_mismatch', 'blocking',
                      f'正文称用神为{element}，预分析喜用为{facts["yongshen"]}',
                      f'claimed={element} expected={facts["yongshen"]}')
            )
            checks['yongshen'] = 'fail'
        else:
            checks['yongshen'] = 'pass'
    else:
        checks['yongshen'] = 'skipped'

    # 6b) 结构化 claim 支撑门（T1/T2，r193 裁定 §2：正式生成与修订发布共用同一门）
    retrieval = normalize_retrieval_state(retrieval_state)
    claim_set, claim_issues, claim_checks = _build_claims(
        raw, facts, chart_gan, chart_wuxing, conclusions, evidence, retrieval,
    )
    issues.extend(claim_issues)
    checks.update(claim_checks)

    # 7) 引用身份与引文真实性（未绑定引文保留全语料逐字兜底）
    if evidence is not None:
        sources = _evidence_sources(evidence)
        known = set(sources)
        corpus = _normalize(' '.join(src['text'] for src in sources.values()))
        cited = {m.group(1) for m in CITATION_RE.finditer(raw)}
        unknown = {c for c in cited if c not in known}
        if unknown:
            issues.append(
                Issue('unknown_citation', 'blocking', '正文引用不存在的证据身份', ','.join(sorted(unknown)))
            )
            checks['citation_id'] = 'fail'
        else:
            checks['citation_id'] = 'pass' if cited else 'skipped'
        spans = _sentence_spans(raw)
        citations = [(m.start(), m.group(1)) for m in CITATION_RE.finditer(raw)]
        misquoted = []
        for match in QUOTE_RE.finditer(raw):
            span = (match.group(1) or match.group(2) or '').strip()
            if not span:
                continue
            if _nearest_citation_id(spans, citations, match.start()):
                continue  # 已绑定引文按它自己的来源校验（citation_source_mismatch）
            if _normalize(span) not in corpus:
                misquoted.append(span[:20])
        if misquoted:
            issues.append(
                Issue('citation_misquote', 'blocking', '引文在证据原文中找不到', ';'.join(misquoted))
            )
            checks['citation_text'] = 'fail'
        else:
            checks['citation_text'] = 'pass' if corpus else 'skipped'
    else:
        checks['citation_id'] = 'skipped'
        checks['citation_text'] = 'skipped'

    blocking = [i for i in issues if i.severity == 'blocking']
    return ValidationResult(ok=not blocking, issues=issues, checks=checks, claims=claim_set)
