"""`pptkit structure <files…> [-o materials]`: the user's documents read for what they say, not only what they hold.

A first pass by rules (no AI service, nothing leaves the machine), every item pointing back to its place:
- each sentence's role in an argument: 배경·현황, 문제, 원인, 해결·방안, 결과·성과, 계획·일정, 요청·결정, 위험 (the heading
  it sits under counts, then its own words and tense);
- the figures as facts: what, from how much to how much, the change (computed, never typed), per what period, which
  way, where it was said (facts.csv);
- the same measure given two different values in two places (to settle before any slide shows it);
- dates with what happens then (timeline.csv), and the to-dos with who and by when (actions.csv);
- topics that run across documents;
- a storyline draft in the listener's order (상황 → 문제·원인 → 해결 → 결과 → 계획·요청) with a key-message candidate.
It is a draft to check, not a verdict: the roles are guesses from wording, and a fact's subject is the words before
its figure.
"""
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROLES = (  # (key, label, words in a heading, words in a sentence), the order breaks ties
    ('ask', '요청·결정', r'요청|건의|결정|승인|협조', r'요청|승인|필요하다|필요합니다|필요함|결정(이|을)?\s*필요|검토(를)?\s*바|부탁|협조'),
    ('risk', '위험', r'위험|리스크|쟁점|우려|고려', r'위험|우려|리스크|제약|한계|불확실|어려울'),
    ('plan', '계획·일정', r'계획|일정|추진\s*방향|로드맵|향후|목표|할\s*일|액션|후속', r'예정|계획|추진한다|추진할|할 것|확대한다|도입한다|목표|까지\s|분기에|하반기|상반기|운영한다|시작한다'),
    ('result', '결과·성과', r'결과|성과|실적|효과|결론|요약|핵심', r'결과|성과|달성|개선되었|개선됐|증가했|감소했|단축되었|단축됐|줄었|늘었|올랐|높아졌|낮아졌|통과|절감'),
    ('solution', '해결·방안', r'방안|개선|추진\s*내용|해결|대책|전략', r'방안|도입|개편|구축|줄이고|면제|적용|추진했|시행|해결|바꾸'),
    ('cause', '원인', r'원인|이유|분석', r'원인|때문|으로 인해|로 인해|탓'),
    ('problem', '문제', r'문제|과제|애로|이슈', r'문제|이탈|불편|부족|지연|어려움|불만|미흡|달했|달한다|하락|떨어'),
    ('context', '배경·현황', r'배경|현황|개요|환경|필요성', r'배경|현황|추세|차지|늘고 있|증가하고 있|커지고|시장|수요|기준'),
)
LABEL = {k: label for k, label, *_ in ROLES} | {'other': '기타'}
UNIT = r'(?:%p|%|만\s?원|억\s?원|조\s?원|천\s?원|원|건|명|개|곳|점|배|초|분|시간|일|주|개월|년|회|단계|대|kg|ms|GB|MB)'
KNUM = r'\d[\d,]*(?:\.\d+)?\s*(?:조|억|만|천)(?:\s*\d[\d,]*(?:\.\d+)?\s*(?:억|만|천))*\s*원?'  # 1만 5천 원, 3억 원
NUM = rf'[+\-−]?[$₩]?(?:{KNUM}|\d[\d,]*(?:\.\d+)?\s*{UNIT}?)'
UP = r'증가|늘|상승|향상|확대|올랐|높아'
DOWN = r'감소|줄|하락|단축|축소|절감|낮아|떨어'
PARTICLE = re.compile(r'(?<=[가-힣A-Za-z0-9]{2})(?:의|이|가|은|는|을|를|과|와|에서|으로|로|에|이며)$')  # not 도: 만족도, 정확도
WEAK = set('만약 당시 결국 처음 지금 이번 그때 나중 약 총 최대 최소 거의 무려 단지 오직 다시 또 그냥 모두 각 매'.split())
SPEAKER = re.compile(r'^\s*(?:\*\*)?(?P<who>나의\s*말|나|사용자|user|you\s*said|you|인터뷰이|답변|a|chatgpt의\s*말|chatgpt\s*said|chatgpt|'
                     r'claude의\s*말|claude|gemini|assistant|ai|질문|인터뷰어|q)(?:\*\*)?\s*(?:[·\-#(\[]?\s*\d+\s*[)\]]?)?\s*:?\s*$', re.I)
PERSON = re.compile(r'^(?:나의\s*말|나|사용자|user|you\s*said|you|인터뷰이|답변|a)$', re.I)
STOP = set('있다 한다 했다 이다 위해 대한 통해 그리고 하는 하며 및 등 것 수 더 또한 다만 기준 전체 매년 평균 주된 대해 이번 해당 관련 '
           '경우 때문 이후 이전 현재 우리 모든 각각 매우 있는 없는 되었다 하였다 있으며 실제 사용 사용자 확인 추가 적용 필요 진행 관련 '
           '내용 결과 문서 다음 기존 기능 화면 처리 방식 부분 정도 이상 이하 모두 각각 하나 여러 직접 바로 다시 아직 이미 이제'.split())


def _flow(src):
    """Headings and paragraphs in reading order: (heading or None, text, where)."""
    items = [(0, level, text, where) for level, text, where in src.heads] + [(1, None, text, where) for text, where in src.paras]
    key = lambda w: int(re.sub(r'\D', '', w) or 0)
    items.sort(key=lambda it: (key(it[3]), it[0]))  # ¶n, l.n and s.n count headings and paragraphs together
    out, heading = [], ''
    for kind, level, text, where in items:
        if kind == 0:
            heading = text
            continue
        out.append((heading, text, where))
    return out


def sentences(text):
    return [s.strip() for s in re.split(r'(?<=[.!?。])\s+|(?<=다\.)(?=\S)', text) if len(s.strip()) >= 4]


def claim(text):
    """Whether a sentence states something: not a question, a separator, a bare address or a label line
    ('PART 04 · 문제 정의', 'STEP 1 · 초기 가설'). Only statements are evidence, figures or dates."""
    t = text.strip().strip('*').strip()
    if re.search(r'[?？]$|(?:나요|까요|습니까|인가요|을까|할까|는지요)$', t):
        return False
    if re.match(r'^[=\-–—_*#~·]{3,}', t) or re.fullmatch(r'[\W\d]*https?://\S+[\W]*', t):
        return False
    if re.match(r'^(?:PART|STEP|CHAPTER|SECTION|Q)\s*\d', t, re.I) or re.match(r'^(?:출처|자료|source)\s*:', t, re.I):
        return False
    if len(t) < 30 and '·' in t and not re.search(r'[.!다요음함됨임죠]$', t):
        return False
    return True


def speaker_of(text):
    """'person' or 'ai' for a speaker label line or heading ('나 · 3', 'ChatGPT의 말:', 'Q:', 'USER'), else None."""
    m = SPEAKER.match(text or '')
    if not m:
        return None
    return 'person' if PERSON.match(re.sub(r'\s+', ' ', m.group('who')).strip()) else 'ai'


def role(sentence, heading=''):
    """(key, label) of a sentence's role: the heading's word weighs twice its own words; tense settles plan vs result."""
    score = Counter()
    for key, _, in_head, in_text in ROLES:
        if heading and re.search(in_head, heading):
            score[key] += 2
        score[key] += min(len(re.findall(in_text, sentence)), 2) * (2 if key == 'cause' else 1)  # 원인·때문 is unambiguous
    if re.search(r'(했|됐|되었|였|었)다\.?$|했음|됨\)?\.?$', sentence):  # done: a result or a solution, not a plan
        score['plan'] -= 1
    if not score or max(score.values()) <= 0:
        return 'other', LABEL['other']
    best = max(score.values())
    for key, *_ in ROLES:
        if score[key] == best:
            return key, LABEL[key]


def _subject(before, after='', sentence=''):
    """What a figure measures: the last few words before it, particle off ('배송 지연 문의가 월 410건' -> 배송 지연 문의),
    a topic's share ('1인 가구는 … 전체 가구의 36%를 차지' -> 1인 가구 비중), or with the event it counts
    ('신규 고객의 48%가 … 이탈했다' -> 신규 고객 이탈)."""
    plain = re.sub(r'\([^)]*\)', ' ', before)  # an aside in brackets is not the measure's name
    plain = re.sub(r'(?:19|20)\d\d\s*년|\d{1,2}\s*월|\d{1,2}\s*일', ' ', DATE.sub(' ', plain))
    clause = re.split(r'[,;:·]|\s(?:그리고|하지만|다만|및|또한)\s|(?:하고|이며|지만|으며|고)\s', plain)[-1]
    drop = ('월', '연', '주', '일', '평균', '약', '총', '전년', '대비', '기준', '까지', '부터', '에서', '은', '는', '이', '가', '을', '를',
            '의', '도', '로', '으로', '에', '와', '과', '및', '대', '결과')
    words = [w for w in re.findall(r'[가-힣A-Za-z0-9][가-힣A-Za-z0-9]*', clause) if w not in drop and not re.fullmatch(r'\d+', w)]
    if words and re.search(r'(?:전에|후에|동안|중에|만에|에서|때)$', words[-1]):  # 'X이 첫 주문 전에 48% 이탈': the X and its event
        doer = [k for k, w in enumerate(words) if re.search(r'(?<=[가-힣A-Za-z0-9])(?:이|가|은|는)$', w)]
        event = re.match(r'\s*(?:(?:가|이)\s+)?(?:[^.,]{0,20}?\s)?([가-힣]{2,})(?:했|됐|되었|하였|한다)', after)
        if doer and event:
            k = doer[-1]
            head = words[max(0, k - 2):k + 1]
            head[-1] = PARTICLE.sub('', head[-1])
            head = [w for w in head if not w.endswith('의')] or head
            return ' '.join(head + [event.group(1)])
    doers = [k for k, w in enumerate(words[:-1]) if re.search(r'(?<=[가-힣]{2})(?:이|가|께서)$', w)]
    if doers and len(words) - doers[-1] > 1:  # '김민수 팀장이 물류 협력사를 2곳' -> 물류 협력사
        words = words[doers[-1] + 1:]
    words = [re.sub(r'(?<=[가-힣A-Za-z0-9]{2})(?:은|는|을|를|에서|에게)$', '', w) for w in words]  # topic and object markers
    genitive = bool(words) and words[-1].endswith('의')
    words = words[-3:]
    while len(words) > 2 and words[0].endswith('의'):  # '앱의 최소 주문 금액' -> '최소 주문 금액'
        words = words[1:]
    if words:
        words[-1] = PARTICLE.sub('', words[-1]) or words[-1]
    subject = ' '.join(w for w in words if w).strip()
    if genitive and re.match(r'\s*(?:을|를)\s*차지', after):  # a share of the whole: the sentence's topic
        topic = re.match(r'\s*([가-힣A-Za-z0-9][가-힣A-Za-z0-9\s]{0,15}?)(?:은|는|이|가)\s', sentence)
        return f'{topic.group(1).strip()} 비중' if topic else f'{subject} 중 비중'
    event = re.match(r'\s*(?:가|이)\s+(?:[^.,]{0,20}?\s)?([가-힣]{2,})(?:했|됐|되었|하였|한다)', after)
    if genitive and event:  # the figure counts an event
        return f'{subject} {event.group(1)}'
    return subject


def _value(text):
    """The number a figure stands for: '1만 5천 원' -> 15000, '-12%p' -> -12."""
    t = text.replace(' ', '').replace('−', '-')
    parts = re.findall(r'(\d[\d,]*(?:\.\d+)?)(조|억|만|천)', t)
    if parts:
        size = {'조': 1e12, '억': 1e8, '만': 1e4, '천': 1e3}
        total = sum(float(n.replace(',', '')) * size[u] for n, u in parts)
        return -total if t.startswith('-') else total
    m = re.match(r'([+\-]?)[$₩]?([\d,]*\.?\d+)', t)
    return float((m.group(1) or '') + m.group(2).replace(',', '')) if m else None


def _unit(text):
    m = re.search(UNIT + r'$', text.replace(' ', ''))
    return m.group(0) if m else ''


RANGE = re.compile(rf'(?<![\d.])(?P<a>\d[\d,]*(?:\.\d+)?)\s*(?P<ua>{UNIT})?\s*(?:~|∼|〜|～|–|—|-)\s*(?P<b>\d[\d,]*(?:\.\d+)?\s*{UNIT})')


def _strong(subject):
    """A subject that names something: not only words like 이번·만약·당시, nor a clause ending in a verb."""
    words = [w for w in subject.split() if w not in WEAK and w not in STOP]
    return bool(words) and not any(re.search(r'(?:다|며|고|서|면|도록|만으로도)$', w) for w in subject.split())


def _named(subject, after):
    """The subject, or when the words before the figure name nothing ('현재 월 40~60건의 주문') the noun after it."""
    if subject and _strong(subject):
        return subject
    m = re.match(r'\s*의\s+([가-힣A-Za-z0-9]{2,})', after)
    if m:
        named = PARTICLE.sub('', m.group(1)) or m.group(1)
        return named if _strong(named) else ''
    return ''


def facts_in(sentence):
    """Figures in a sentence as facts: {subject, from, to, change, per, way, text}. A range ('70-80%', '20~30분',
    '월 40~60건') is one value, never a negative number."""
    from .html_portfolio import _delta
    out, used = [], []
    for m in RANGE.finditer(sentence):
        if re.match(r'\s*(?:년|월|일)\b', sentence[m.end():]):
            continue
        b = m.group('b').strip()
        a = m.group('a') + (m.group('ua') or '').strip()
        if _unit(a) and _unit(a) != _unit(b):
            continue  # '3시간-2일' is two figures
        subject = _named(_subject(sentence[:m.start()], sentence[m.end():], sentence), sentence[m.end():])
        used.append(m.span())
        if not subject:
            continue
        per = re.search(r'(월|연|주|하루|분기)\s*$', sentence[:m.start()])
        out.append({'subject': subject, 'from': '', 'to': f"{m.group('a')}~{b}", 'change': '', 'per': per.group(1) if per else '',
                    'way': ''})
    for m in re.finditer(rf'(?P<a>{NUM})\s*(?:→|->|⇒|➜)\s*(?P<b>{NUM})', sentence):  # '응답 시간 12분 → 4분'
        a, b = m.group('a').strip(), m.group('b').strip()
        if not _unit(a) and _unit(b):
            a += _unit(b)
        va, vb = _value(a), _value(b)
        way = '' if va is None or vb is None or va == vb else ('증가' if vb > va else '감소')
        out.append({'subject': _subject(sentence[:m.start()], sentence[m.end():], sentence), 'from': a, 'to': b, 'change': _delta(a, b) or '',
                    'per': '', 'way': way})
        used.append(m.span())
    for m in re.finditer(rf'(?P<a>{NUM})\s*에서\s*(?P<b>{NUM})\s*(?:으로|로)\s*(?P<verb>[가-힣]+)?', sentence):
        a, b = m.group('a').strip(), m.group('b').strip()
        if not _unit(a) and _unit(b):
            a += _unit(b)
        verb = m.group('verb') or ''
        way = '증가' if re.search(UP, verb) else '감소' if re.search(DOWN, verb) else '개선' if '개선' in verb else ''
        out.append({'subject': _subject(sentence[:m.start()], sentence[m.end():], sentence), 'from': a, 'to': b, 'change': _delta(a, b) or '',
                    'per': '', 'way': way})
        used.append(m.span())
    for m in re.finditer(rf'(?:(?P<per>월|연|주|일|분기|하루)\s*)?(?P<v>{NUM})\s*(?:가량|정도|이상|이하|가까이)?\s*(?P<verb>{UP}|{DOWN})', sentence):
        if any(s <= m.start() < e for s, e in used):
            continue
        v = m.group('v').strip()
        verb = m.group('verb')
        way = '증가' if re.search(UP, verb) else '감소'
        signed = v if v[0] in '+-−' else (('-' if way == '감소' else '+') + v)
        out.append({'subject': _subject(sentence[:m.start()], sentence[m.end():], sentence), 'from': '', 'to': '', 'change': signed.replace('−', '-'),
                    'per': m.group('per') or '', 'way': way})
        used.append(m.span())
    for m in re.finditer(rf'(?P<v>{NUM})', sentence):
        if any(s <= m.start() < e for s, e in used) or not _unit(m.group('v')):
            continue
        if m.group('v')[0] in '+-−' and m.start() and sentence[m.start() - 1].isdigit():
            continue  # the second half of '40-60' with no unit on the first: not a negative figure
        if re.match(r'\s*(?:년|월|일)\b', sentence[m.end():]) or re.fullmatch(r'(19|20)\d\d년?', m.group('v').strip()):
            continue  # a date, not a measure
        if re.fullmatch(r'\d{1,2}\s*일', m.group('v').strip()) and re.search(r'\d{1,2}\s*월\s*$', sentence[:m.start()]):
            continue  # the day of '12월 24일'
        tail = sentence[m.end():m.end() + 8]
        if re.match(r'\s*(?:에서|부터)', tail):
            continue
        subject = _named(_subject(sentence[:m.start()], sentence[m.end():], sentence), sentence[m.end():])
        if not subject:
            continue
        per = re.search(r'(월|연|주|하루|분기)\s*$', sentence[:m.start()])
        out.append({'subject': subject, 'from': '', 'to': m.group('v').strip(), 'change': '', 'per': per.group(1) if per else '',
                    'way': ''})
    return out


def _measure(value):
    """A value to compare for conflicts: a range as (low, high), a figure as a number."""
    if '~' in value:
        lo, hi = value.split('~', 1)
        return (_value(lo), _value(hi))
    return _value(value)


DATE = re.compile(r'(?P<when>(?:(?:19|20)\d\d\s*년\s*)?(?:\d{1,2}\s*월(?:\s*\d{1,2}\s*일)?|[1-4]\s*분기|상반기|하반기)'
                  r'|(?:19|20)\d\d[.\-/]\d{1,2}(?:[.\-/]\d{1,2})?|다음\s*주\s*[월화수목금토일]?요?일?|이번\s*주|다음\s*달|연말|연내)'
                  r'(?P<until>\s*까지)?')


def timeline_in(sentence):
    out = []
    for m in DATE.finditer(sentence):
        when = re.sub(r'\s+', ' ', m.group('when')).strip()
        if re.fullmatch(r'(19|20)\d\d\s*년', when):
            continue
        what = re.sub(r'\s+', ' ', (sentence[:m.start()] + ' ' + sentence[m.end():])).strip(' ,.:-·()')
        what = re.sub(r'^(?:에는|에서|에|까지|부터|중|내)\s+|^\(?\d{1,2}\)\s*:?\s*', '', what)
        out.append({'when': when + (' 까지' if m.group('until') else ''), 'what': what[:80]})
    return out


_AFTER = r'(?=(?:이|가|은|는|께서|께|에게|에서|의|과|와|도|이랑)?(?:[^가-힣]|$))'  # a particle may follow, a longer word may not
WHO = re.compile(r'(?P<who>[가-힣]{2,4}\s*(?:팀장|본부장|부장|과장|차장|대리|주임|매니저|책임|선임|님|씨)' + _AFTER +
                 r'|[가-힣A-Za-z]{2,10}(?:팀|본부|센터|사업부|위원회)' + _AFTER + ')')


def action_in(sentence, heading=''):
    """A to-do: who, what, by when, when the sentence assigns work (or sits under a 할 일 heading)."""
    todo = re.search(r'할\s*일|액션|todo|후속|담당', heading, re.I)
    if not (todo or re.search(r'까지|기한|담당|해야|하기로|예정|요청', sentence)):
        return None
    who = WHO.search(sentence)
    when = DATE.search(sentence)
    if not (who or when) or (not todo and not who) or len(sentence) > 120:
        return None
    if not todo and re.search(r'(?:었|였|했)(?:고|다|음|습니다|어요)|(?:담당|수행)한다', sentence):
        return None  # what someone did or is in charge of, not a task handed out
    if not todo and not (when or re.search(r'해야|하기로|예정|요청|부탁|까지', sentence)):
        return None
    what = sentence
    for m in (who, when):
        if m:
            what = what.replace(m.group(0), ' ')
    what = re.sub(r'^\W+|[\s,:·()]+$', '', re.sub(r'\s+', ' ', re.sub(r'\b(?:이|가|이서|께서)\s', ' ', what))).strip()
    return {'who': who.group('who').strip() if who else '', 'what': what[:80],
            'when': re.sub(r'\s+', ' ', when.group(0)).strip() if when else ''}


def table_facts(rows, ref, section='', limit=40):
    """A table's figures as facts named by row and column ('Flash Lite (v2) · 메뉴명 재현율' = '220/232 (95%)'), within the
    section the table sits in (two tables of two test sets are two measurements, not a conflict). A cell that is mostly
    words ('3개 메뉴 + 손글씨 수량') is description, not a figure."""
    if len(rows) < 2 or len(rows[0]) < 2:
        return []
    header, out = rows[0], []
    for row in rows[1:limit + 1]:
        label = row[0].strip()
        for c, cell in enumerate(row[1:], 1):
            cell = cell.strip()
            if c >= len(header) or not label or not re.search(r'\d', cell) or len(cell) > 40:
                continue
            words = re.sub(r'[\d.,/%()~+\-−$₩:\s]|' + UNIT + r'|[a-z]{1,2}\b', '', cell)
            if len(words) > 3:
                continue
            pct = re.search(r'[\d.]+\s*%p?', cell)
            out.append({'subject': f'{label} · {header[c].strip()}', 'from': '', 'to': cell, 'change': '', 'per': '', 'way': '',
                        'measure': pct.group(0) if pct else cell, 'section': section, 'text': ' | '.join(row)[:160],
                        'ref': ref, 'role': '표'})
    return out


def _section(src, where):
    """The heading above a place in the document."""
    n = int(re.sub(r'\D', '', where) or 0)
    above = [(int(re.sub(r'\D', '', w) or 0), t) for _, t, w in src.heads if int(re.sub(r'\D', '', w) or 0) <= n]
    return max(above)[1] if above else ''


def _key(subject):
    return re.sub(r'[^가-힣A-Za-z0-9]', '', subject)


def _words(text):
    out = []
    for w in re.findall(r'[가-힣]{2,}', text):
        w = PARTICLE.sub('', w)
        if len(w) >= 2 and w not in STOP and not re.search(r'(했|됐|되었|였|한다|된다|이다|있다|없다)$', w):
            out.append(w)
    return out


def _pos(where):
    return int(re.sub(r'\D', '', where) or 0)


def _speakers(src):
    """Where each speaker's turn starts in a conversation (a chat export, an interview transcript): [(place, 'person'|'ai')].
    Empty unless both a person and an AI or interviewer speak."""
    marks = sorted([(_pos(w), sp) for _, t, w in src.heads if (sp := speaker_of(t))] +
                   [(_pos(w), sp) for t, w in src.paras if (sp := speaker_of(t))])
    return marks if len(marks) >= 2 and {sp for _, sp in marks} == {'person', 'ai'} else []


def _at(marks, where):
    who, pos = None, _pos(where)
    for p, sp in marks:
        if p > pos:
            break
        who = sp
    return who


def structure(paths, out='materials'):
    from .intake import read_source
    from .web_source import localize
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    paths, fetched, failed = localize(paths, out)
    head = ''.join(f'- 웹 주소: {n}\n' for n in fetched) + ''.join(f'- 읽지 못한 주소: {f}\n' for f in failed)
    rows, facts, timeline, actions, skipped = [], [], [], [], []
    turns = [0, 0]  # a conversation's turns: the person's, the AI's or interviewer's
    for path in paths:
        try:
            src = read_source(path)
        except Exception as exc:
            skipped.append(f'{Path(path).name}({type(exc).__name__})')
            continue
        if src is None:
            skipped.append(Path(path).name)
            continue
        marks = _speakers(src)
        if marks:
            turns[0] += sum(1 for _, sp in marks if sp == 'person')
            turns[1] += sum(1 for _, sp in marks if sp == 'ai')
        for rows_, where in src.tables:
            facts += [{**f, 'speaker': _at(marks, where)} for f in table_facts(rows_, f'{src.path.name} {where}', _section(src, where))]
        for heading, text, where in _flow(src) + [('발표자 노트', t, w) for t, w in src.notes]:
            if speaker_of(text) or speaker_of(heading) and heading == text:
                continue  # a speaker label line, not content
            speaker = _at(marks, where)
            for sentence in sentences(text):
                said = claim(sentence)
                key, label = role(sentence, heading) if said else ('other', LABEL['other'])
                ref = f'{src.path.name} {where}'
                rows.append({'role': key, 'label': label, 'text': sentence, 'ref': ref, 'heading': heading, 'claim': said,
                             'speaker': speaker})
                if not said:
                    continue  # a question, a separator or a label: no figures, dates or to-dos from it
                for f in facts_in(sentence):
                    facts.append({**f, 'text': sentence, 'ref': ref, 'role': label, 'speaker': speaker})
                for t in timeline_in(sentence):
                    timeline.append({**t, 'ref': ref, 'role': label})
                a = action_in(sentence, heading)
                if a:
                    actions.append({**a, 'ref': ref})
    # the same measure with two values in two places
    by = defaultdict(list)
    for f in facts:
        value = f.get('measure') or f['to']
        if f['subject'] and value and (_unit(value) or f['role'] == '표') and len(_key(f['subject'])) >= 3:
            by[(f.get('section', ''), _key(f['subject']), _unit(value), f['per'])].append((f, _measure(value)))
    conflicts = []
    for (section, k, unit, per), group in by.items():
        places = defaultdict(set)
        for f, v in group:
            if v is not None:
                places[v].add(f['ref'])
        refs = {r for rs in places.values() for r in rs}
        if len(places) > 1 and len(refs) > 1 and not any(len(rs) == len(refs) for rs in places.values()):
            # two values said in two different places (two figures in one sentence are a comparison, not a conflict)
            conflicts.append((group[0][0]['subject'], sorted({f"{f.get('measure') or f['to']}({f['ref']})" for f, _ in group})))
    # topics across documents
    seen = defaultdict(set)
    count = Counter()
    for r in rows:
        for w in set(_words(r['text'])):
            seen[w].add(r['ref'].split(' ')[0])
            count[w] += 1
    # topics are the documents' own terms: what their figures measure and what their headings name
    domain = {w for f in facts for w in _words(f['subject'])} | {w for r in rows for w in _words(r['heading'])}
    topics = [(w, count[w], sorted(seen[w])) for w in count if count[w] >= 2 and (w in domain or not domain)]
    topics.sort(key=lambda t: (-len(t[2]), -t[1]))
    # storyline
    def pick(key, n, numbers_first=True):
        cand = [r for r in rows if r['role'] == key and r.get('claim', True)
                and (len(r['text']) >= 25 or re.search(r'[.!다요음함됨임죠]$', r['text']))]  # a sentence, not a bold label
        # in a conversation the person's own words come first; the AI's summaries only fill a gap
        cand.sort(key=lambda r: (r.get('speaker') == 'ai', -bool(re.search(r'\d', r['text'])) if numbers_first else 0))
        return cand[:n]
    measured = lambda r: bool(re.search(rf'\d[\d,.]*\s*{UNIT}', r['text']))  # a figure with its unit, not a version number
    said = [r for r in rows if r.get('claim', True)]
    said.sort(key=lambda r: r.get('speaker') == 'ai')  # stable: the person's words first, then in reading order
    concluded = sorted((r for r in said if re.search(r'결론|요약|핵심', r['heading'])), key=lambda r: -measured(r))
    results = [r for r in concluded if measured(r)] + [r for r in said if r['role'] == 'result' and measured(r)] + concluded
    key_message = results[0] if results else (pick('solution', 1) or pick('ask', 1) or [None])[0]
    story = [('상황', pick('context', 2)), ('문제·원인', pick('problem', 2) + pick('cause', 1)), ('해결', pick('solution', 2)),
             ('결과', pick('result', 3)), ('계획·요청', pick('plan', 2) + pick('ask', 1) + pick('risk', 1))]
    _write_files(out, rows, facts, timeline, actions, conflicts, topics)
    titles = [t for p_ in paths for t in [_first_title(p_)] if t]
    return head + _report(rows, facts, timeline, actions, conflicts, topics, story, key_message, skipped, out, titles, turns)


def _first_title(path):
    from .intake import read_source
    try:
        src = read_source(path)
    except Exception:
        return ''
    if not src:
        return ''
    title = min(src.heads, key=lambda h: (h[0] or 9))[1] if src.heads else ''
    if not title or re.match(r'^(?:\d+|[ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ]+)[.)]\s', title):  # a numbered section, not the document's title
        title = src.path.stem.replace('_', ' ')
    return title


def _outline(story, facts, timeline, actions, key_message, titles):
    """The storyline as slides: a title to rewrite as one conclusion, the evidence by place, and the part that shows it."""
    lines = ['', '### 장 구성 초안(제목은 결론 한 문장으로 다시 쓰기)', f'- 1 표지: {titles[0] if titles else "제목"}']
    n = 2
    results = [f for f in facts if f['role'] == '결과·성과' and (f['to'] or f['change'])]
    if key_message:
        lines.append(f"- {n} 요약: {key_message['text'][:60]} + 핵심 수치 {min(3, len(results))}개"
                     " → pptkit html portfolio stats \"값|무엇|맥락\" (가로) 또는 pptkit html facts (세로)")
        n += 1
    for name, items in story:
        if not items:
            continue
        refs = ', '.join(r['ref'] for r in items[:3])
        refs_set = {r['ref'] for r in items}
        moved = [f for f in facts if f['from'] and f['ref'] in refs_set]
        part = ''
        if moved:
            f = moved[0]
            part = f' → 전후 비교: pptkit html portfolio compare … "{f["subject"]}|{f["from"]}|{f["to"]}"'
        elif name == '계획·요청' and timeline:
            part = ' → 일정: pptkit html gantt(시점은 timeline.csv)'
        elif any(re.search(rf'\d[\d,.]*\s*{UNIT}', r['text']) for r in items):
            part = ' → 수치가 주인공이면 pptkit html facts, 추세면 차트'
        lines.append(f'- {n} {name}: {items[0]["text"][:50]} ({refs}){part}')
        n += 1
    if actions:
        lines.append(f'- {n} 할 일: 할 일·담당·기한 표 {len(actions)}행(actions.csv) → 네이티브 표')
    return lines


def _write_files(out, rows, facts, timeline, actions, conflicts, topics):
    def table(name, header, data):
        with open(out / name, 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(data)
    table('facts.csv', ['지표', '이전', '이후·값', '변화', '기간', '방향', '출처', '문장'],
          [[f['subject'], f['from'], f['to'], f['change'], f['per'], f['way'], f['ref'], f['text']] for f in facts])
    table('timeline.csv', ['시점', '내용', '역할', '출처'], [[t['when'], t['what'], t['role'], t['ref']] for t in timeline])
    table('actions.csv', ['할 일', '담당', '기한', '출처'], [[a['what'], a['who'], a['when'], a['ref']] for a in actions])
    lines = ['# 자료 구조화', '']
    for key, label, *_ in ROLES + (('other', '기타', '', ''),):
        group = [r for r in rows if r['role'] == key]
        if group:
            lines += [f'## {label} ({len(group)})'] + [f"- {r['text']}  ({r['ref']})" for r in group] + ['']
    if conflicts:
        lines += ['## 숫자가 다른 곳'] + [f'- {s}: ' + ' / '.join(v) for s, v in conflicts] + ['']
    (out / 'structure.md').write_text('\n'.join(lines), encoding='utf-8')
    (out / 'structure.json').write_text(json.dumps({'sentences': rows, 'facts': facts, 'timeline': timeline, 'actions': actions,
                                                    'conflicts': conflicts, 'topics': topics[:30]}, ensure_ascii=False, indent=1),
                                        encoding='utf-8')


def _report(rows, facts, timeline, actions, conflicts, topics, story, key_message, skipped, out, titles=(), turns=(0, 0)):
    roles = Counter(r['label'] for r in rows if r.get('claim', True))
    asked = sum(1 for r in rows if not r.get('claim', True))
    ai = lambda r: '(AI) ' if r.get('speaker') == 'ai' else ''
    lines = [f'## 자료 구조화: 문장 {len(rows)}개 · 수치 사실 {len(facts)}개 · 일정 {len(timeline)}개 · 할 일 {len(actions)}개',
             '- 역할: ' + ' · '.join(f'{k} {v}' for k, v in roles.most_common()) + (f' · 질문·구분선 {asked}(근거에서 뺌)' if asked else '')]
    if turns[0] and turns[1]:
        lines.append(f'- 대화 자료: 사람 {turns[0]}차례 · AI·질문자 {turns[1]}차례. 근거는 사람이 한 말을 먼저 골랐습니다. '
                     '(AI) 표시는 AI나 질문자가 정리한 문장이니 사람이 실제로 한 말인지 확인하세요.')
    if key_message:
        lines.append(f"- 핵심 메시지 후보: {ai(key_message)}{key_message['text']} ({key_message['ref']})")
    lines.append('')
    lines.append('### 스토리라인 초안(듣는 사람의 순서)')
    for name, items in story:
        if items:
            lines.append(f'- {name}: ' + ' / '.join(f"{ai(r)}{r['text'][:70]} ({r['ref']})" for r in items))
    if facts:
        lines += ['', f'### 수치 사실 → {out.name}/facts.csv']
        for f in sorted(facts, key=lambda f: f.get('speaker') == 'ai')[:12]:  # the person's own figures first
            what = (f"{f['from']} → {f['to']}" + (f" ({f['change']})" if f['change'] else '')) if f['from'] else \
                (f"{f['per'] + ' ' if f['per'] else ''}{f['change']}" if f['change'] else f"{f['per'] + ' ' if f['per'] else ''}{f['to']}")
            lines.append(f"- {ai(f)}{f['subject'] or '(지표 미상)'}: {what}{' · ' + f['way'] if f['way'] else ''}  [{f['role']}] ({f['ref']})")
        if len(facts) > 12:
            lines.append(f'- … {len(facts) - 12}개 더')
    if conflicts:
        lines += ['', '### ⚠ 숫자가 다른 곳(슬라이드에 쓰기 전에 어느 쪽이 맞는지 확인)']
        lines += [f'- {s}: ' + ' / '.join(v) for s, v in conflicts]
    if timeline:
        lines += ['', f'### 일정 → {out.name}/timeline.csv (pptkit html gantt의 재료)']
        lines += [f"- {t['when']}: {t['what']} ({t['ref']})" for t in timeline[:8]]
    if actions:
        lines += ['', f'### 할 일 → {out.name}/actions.csv']
        lines += [f"- {a['what']} · 담당 {a['who'] or '미정'} · 기한 {a['when'] or '미정'} ({a['ref']})" for a in actions[:8]]
    cross = [t for t in topics if len(t[2]) >= 2][:8]
    if cross:
        lines += ['', '### 여러 문서에 걸친 주제(한 장에 모을 후보)']
        lines += [f'- {w}: {n}번 · ' + ', '.join(files) for w, n, files in cross]
    lines += _outline(story, facts, timeline, actions, key_message, list(titles))
    if skipped:
        lines += ['', '- 읽지 않은 파일(글이 없는 형식): ' + ', '.join(skipped)]
    lines += ['', f'전체: {out.name}/structure.md(역할별 문장) · structure.json. 역할은 표현으로 추정한 것이니 확인 후 쓰세요.']
    return '\n'.join(lines)
