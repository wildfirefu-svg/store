"""四书供给身份常量（v4）。

本模块只含常量与纯函数：不导入任何产品模块，不读写文件，不联网，无副作用。

`SUPPLY_MANIFEST_JSON` 是逐字节权威文本；`SUPPLY_ID` 必须等于它的 SHA-256。
规范化格式见 `classic-supply-manifest-v4`：清单只含数据字段，解释性文字
（derivation 等）不进哈希，另行成文，以便措辞修订不再改变供给身份。
"""

SCHEMA = 'classic-supply-manifest-v4'

# 逐字节权威文本（1,276 B，无换行）。修改它必须同时更新 SUPPLY_ID。
SUPPLY_MANIFEST_JSON = '{"book_order":["qiongtongbaojian","zipingzhenquan"],"members":[{"bytes":906027,"items":2312,"kind":"file","name":"rules/qiongtongbaojian","path":"knowledge_base/classic_texts/qiongtongbaojian/all_rules.json","sha256":"894901a1a6e9095d7201245fbe4231b94c4e09d36aea372ff9090c26502c5007"},{"bytes":70724,"items":156,"kind":"file","name":"rules/zipingzhenquan","path":"knowledge_base/classic_texts/zipingzhenquan/all_rules.json","sha256":"be6c01562f7f47d337715801a64d4161ab24e4f9dbe6692e03222b6623230a43"},{"bytes":1627,"items":106,"kind":"derived","name":"chapter/qiongtongbaojian","sha256":"3e31b096931df8060c153ec3a7b125f26e72967418baef7cf528807242db12bb"},{"bytes":613,"items":21,"kind":"derived","name":"chapter/zipingzhenquan","sha256":"8a733fa83173fe14cf1a41d0ef152e590916c428521e209323d94dceb6bb0803"},{"bytes":601,"items":40,"kind":"derived","name":"excluded_rule_ids","sha256":"37e3ae553a6828ccfb13e9236248f54659469db92a5807e18dbaeed71cd88802"},{"bytes":461,"items":7,"kind":"derived","name":"chapter_corrections","sha256":"4b2c509d63db5544f34baef9a24c4bf0705e3174c1b9a7bef5d442167e690be1"},{"bytes":378,"items":10,"kind":"constant","name":"topic_kw_map","sha256":"4e779569c70601844d9fe8f44184c381a0aa2701d5304e483e7b080d76077ba9"}],"schema":"classic-supply-manifest-v4"}'

SUPPLY_MANIFEST_BYTES = 1276

# 由 SUPPLY_MANIFEST_JSON 的字节直接得出；verify_manifest() 可随时复核。
SUPPLY_ID = 'ecf621d33cbbefc0af6cdda5d21c78bc38a96a2904b48cd97009ca655c3662db'

ALGO_VERSION = 'classic-select-v1'

# ALGO_PARAMS 的逐字节权威文本（309 B，无换行）：把「选择算法本身」也钉住。
# 规范化同清单：json.dumps(sort_keys=True, separators=(',', ':'), ensure_ascii=False)。
# 与 SUPPLY_MANIFEST 分工明确：清单钉输入（读了哪批规则），本常量钉算法。
#
# 语义精确性（2026-12-02 换定为 (b)）：`separator` 的值是单字符 U+0000，
# json.dumps 把它序列化为 6 字符转义 "\u0000"；json.loads 回读即 NUL 字符，
# 与 classic_rule_supply._SEPARATOR 逐字符相等，不存在语义漂移。
ALGO_PARAMS_JSON = '{"dedupe_key":["rule_text","original_text","subject","condition"],"exclude_by":["id","body"],"flatten":"all_whitespace","length_filter":"before_count","line_limit":240,"max_injected":1,"min_candidates":3,"scoring":["hit_count_desc","first_hit_asc","rule_id_asc"],"separator":"\\u0000","terms":["topic_kw_map"]}'

ALGO_PARAMS_BYTES = 309

# 由 ALGO_PARAMS_JSON 的字节直接得出；verify_algo_params() 可随时复核。
ALGO_PARAMS_SHA = '87170ea5aa17d0a4dbd7729f7c477a56f1b790737c93a960aea2a37db46e435d'

# 选择状态：关态（未读取经典）不生成令牌，也不写任何字段。
STATE_SELECTED = 'selected'          # 已选出并注入一条规则
STATE_VERIFIED_EMPTY = 'verified_empty'  # 已核验供给，最终合格数 0/1/2
STATE_UNVERIFIED = 'unverified'      # 核验未完成或失败：只作诊断键

STATES = frozenset((STATE_SELECTED, STATE_VERIFIED_EMPTY, STATE_UNVERIFIED))

TOKEN_PREFIX = 'v3'


def _is_sha256_hex(value):
    if not isinstance(value, str) or len(value) != 64:
        return False
    return all(c in '0123456789abcdef' for c in value)


def manifest_bytes():
    """返回权威清单的未编码字节。"""

    return SUPPLY_MANIFEST_JSON.encode('utf-8')


def manifest_sha256():
    """返回权威清单的 SHA-256（十六进制小写）。"""

    import hashlib

    return hashlib.sha256(manifest_bytes()).hexdigest()


def verify_manifest():
    """复核内置清单与 SUPPLY_ID 是否一致。

    返回 (ok, sha256_hex, byte_count)。纯计算，无 I/O。
    """

    sha = manifest_sha256()
    size = len(manifest_bytes())
    ok = sha == SUPPLY_ID and size == SUPPLY_MANIFEST_BYTES
    return ok, sha, size


def verify_algo_params():
    """复核 ALGO_PARAMS 文本与 ALGO_PARAMS_SHA 是否一致。

    返回 (ok, sha256_hex, byte_count)。纯计算，无 I/O。
    """

    import hashlib

    raw = ALGO_PARAMS_JSON.encode('utf-8')
    sha = hashlib.sha256(raw).hexdigest()
    ok = sha == ALGO_PARAMS_SHA and len(raw) == ALGO_PARAMS_BYTES
    return ok, sha, len(raw)


def token(state, rule_id='-', block_sha='-'):
    """构造供给身份令牌；参数不合规时抛出而不降级。

    `state` 必须是 STATES 之一；`selected` 必须给出规则 ID 与 64 位十六进制的
    注入片段摘要；另两种状态不得携带片段摘要。
    """

    if state not in STATES:
        raise ValueError('unknown_state:%r' % (state,))
    if not _is_sha256_hex(ALGO_PARAMS_SHA):
        raise RuntimeError('algo_params_sha_not_approved')
    if state == STATE_SELECTED:
        if not rule_id or rule_id == '-':
            raise ValueError('selected_requires_rule_id')
        if not _is_sha256_hex(block_sha):
            raise ValueError('selected_requires_block_sha256')
    else:
        rule_id = '-'
        block_sha = '-'
    return '%s|supply=%s|algo=%s:%s|state=%s|rule=%s|block=%s' % (
        TOKEN_PREFIX, SUPPLY_ID, ALGO_VERSION, ALGO_PARAMS_SHA,
        state, rule_id, block_sha,
    )


# --- 派生常量：排除集与章题修正 -------------------------------------------
#
# 二者都是供给清单成员的逐字节权威文本（kind=derived），只存规范化 JSON：
# sort_keys=True、separators=(',', ':')、ensure_ascii=False、无尾换行。
# 解释性文字（为何排除、如何定位）不进哈希，另行成文。
#
# 使用方一律经 excluded_rule_ids() / chapter_corrections() 取值：这两个函数
# 每次复核长度与 SHA-256，漂移即抛出，不返回半可信数据（fail-closed）。

EXCLUDED_RULE_IDS_JSON = '["qtbj_008_015","qtbj_009_015","qtbj_012_021","qtbj_012_022","qtbj_012_023","qtbj_015_009","qtbj_015_010","qtbj_017_010","qtbj_017_011","qtbj_017_020","qtbj_017_021","qtbj_020_014","qtbj_020_015","qtbj_024_009","qtbj_024_010","qtbj_024_021","qtbj_032_014","qtbj_032_028","qtbj_034_027","qtbj_039_019","qtbj_039_037","qtbj_041_011","qtbj_042_008","qtbj_042_009","qtbj_042_018","qtbj_042_019","qtbj_047_023","qtbj_056_017","qtbj_056_034","qtbj_056_035","qtbj_079_008","qtbj_084_022","qtbj_086_008","qtbj_090_020","qtbj_091_010","qtbj_094_000","qtbj_095_005","qtbj_104_010","qtbj_104_011","zpzq_005_000"]'
EXCLUDED_RULE_IDS_BYTES = 601
EXCLUDED_RULE_IDS_SHA256 = '37e3ae553a6828ccfb13e9236248f54659469db92a5807e18dbaeed71cd88802'

CHAPTER_CORRECTIONS_JSON = '[{"actual":"三夏乙木总论","claimed":"三夏乙木","rules":25},{"actual":"三春乙木总论","claimed":"三春乙木","rules":31},{"actual":"三春甲木总论","claimed":"三春甲木","rules":27},{"actual":"三秋甲木总论","claimed":"三秋甲木","rules":32},{"actual":"四月丙火","claimed":"五月丙火","rules":12},{"actual":"三春戊土","claimed":"正二月戊土","rules":13},{"actual":"五月丙火","claimed":"正月丙火","rules":1}]'
CHAPTER_CORRECTIONS_BYTES = 461
CHAPTER_CORRECTIONS_SHA256 = '4b2c509d63db5544f34baef9a24c4bf0705e3174c1b9a7bef5d442167e690be1'

_EXCLUDED_RULE_IDS_COUNT = 40
_CHAPTER_CORRECTIONS_COUNT = 7


def _pinned_payload(name, text, size, sha):
    """复核一段逐字节权威文本；长度或摘要不符即抛出。"""

    import hashlib

    raw = text.encode('utf-8')
    if len(raw) != size:
        raise RuntimeError('pinned_bytes_mismatch:%s' % (name,))
    if hashlib.sha256(raw).hexdigest() != sha:
        raise RuntimeError('pinned_sha256_mismatch:%s' % (name,))
    return raw


def excluded_rule_ids():
    """返回 40 条排除规则 ID（元组，升序，含跨书条目）。"""

    import json

    raw = _pinned_payload('excluded_rule_ids', EXCLUDED_RULE_IDS_JSON,
                          EXCLUDED_RULE_IDS_BYTES, EXCLUDED_RULE_IDS_SHA256)
    items = json.loads(raw.decode('utf-8'))
    if not isinstance(items, list) or len(items) != _EXCLUDED_RULE_IDS_COUNT:
        raise RuntimeError('pinned_shape_mismatch:excluded_rule_ids')
    if items != sorted(items) or len(set(items)) != len(items):
        raise RuntimeError('pinned_shape_mismatch:excluded_rule_ids_order')
    return tuple(items)


def chapter_corrections():
    """返回 7 条章题修正行（元组，按 claimed 升序，每行是独立 dict）。"""

    import json

    raw = _pinned_payload('chapter_corrections', CHAPTER_CORRECTIONS_JSON,
                          CHAPTER_CORRECTIONS_BYTES, CHAPTER_CORRECTIONS_SHA256)
    rows = json.loads(raw.decode('utf-8'))
    if not isinstance(rows, list) or len(rows) != _CHAPTER_CORRECTIONS_COUNT:
        raise RuntimeError('pinned_shape_mismatch:chapter_corrections')
    claimed = [row.get('claimed') for row in rows]
    if claimed != sorted(claimed) or len(set(claimed)) != len(claimed):
        raise RuntimeError('pinned_shape_mismatch:chapter_corrections_order')
    for row in rows:
        if set(row) != {'actual', 'claimed', 'rules'}:
            raise RuntimeError('pinned_shape_mismatch:chapter_corrections_keys')
        if not isinstance(row['rules'], int) or row['rules'] < 1:
            raise RuntimeError('pinned_shape_mismatch:chapter_corrections_counts')
    return tuple(rows)


def chapter_correction_map():
    """把修正行折成 claimed -> actual 查询表。"""

    return {row['claimed']: row['actual'] for row in chapter_corrections()}


def verify_pinned_members():
    """复核两段派生常量与清单成员声明逐项一致。

    返回 (ok, details)，details 为 (name, ok, bytes, sha256) 元组。
    """

    import hashlib
    import json

    manifest = json.loads(SUPPLY_MANIFEST_JSON)
    members = {item.get('name'): item for item in manifest.get('members', [])}
    details = []
    for name, text, size, sha, count in (
        ('excluded_rule_ids', EXCLUDED_RULE_IDS_JSON, EXCLUDED_RULE_IDS_BYTES,
         EXCLUDED_RULE_IDS_SHA256, _EXCLUDED_RULE_IDS_COUNT),
        ('chapter_corrections', CHAPTER_CORRECTIONS_JSON,
         CHAPTER_CORRECTIONS_BYTES, CHAPTER_CORRECTIONS_SHA256,
         _CHAPTER_CORRECTIONS_COUNT),
    ):
        raw = text.encode('utf-8')
        digest = hashlib.sha256(raw).hexdigest()
        member = members.get(name) or {}
        ok = (
            len(raw) == size == member.get('bytes')
            and digest == sha == member.get('sha256')
            and member.get('kind') == 'derived'
            and member.get('items') == count
        )
        details.append((name, ok, len(raw), digest))
    return all(item[1] for item in details), tuple(details)
