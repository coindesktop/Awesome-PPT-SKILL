"""Words the audience may not know, on the slides and in the speaker notes: `pptkit html plain deck.html --level 0`.

A deck written by someone in the field is full of words the room may not share (MVP, 파싱, 피보팅, 병목, 암묵지).
--level says who listens: 0 everyone, students (Lv.0, middle-school words), 1 office workers, 2 people in the same
field. Each word in the glossary has a difficulty; a word harder than the level is listed with the slides and notes it
is in, the first place it appears and a plain wording, unless its first use already explains it ("첫 버전(MVP)").
Acronyms the glossary does not know, and (for level 0) English phrases, are listed too. The list is also written as
plain.tsv (word, plain wording, scope all|first); edit it and `--apply plain.tsv` puts the plain words into the text
of the slides and the notes only (never into tags, styles or chart data), longer words first, each once, and fixes the
particle after a replaced word (구현을 -> 만들기를). The deck is kept as deck.html.bak.
"""
import html as _html
import re
from pathlib import Path

LEVELS = {0: '일반인·학생(Lv.0)', 1: '일반 직장인', 2: '같은 분야 실무자'}

# word: (difficulty 1 office-common, 2 startup/tech, 3 specialist, plain wording)
GLOSSARY = {
    # 1: an office knows these; students and the general public may not
    '솔루션': (1, '해결책'), '프로세스': (1, '일의 순서'), '리소스': (1, '쓸 수 있는 사람·시간·돈'), '인사이트': (1, '알게 된 점'),
    '니즈': (1, '필요한 것'), '컨펌': (1, '확인받기'), '태스크': (1, '할 일'), '레퍼런스': (1, '참고 사례'), '벤치마킹': (1, '다른 곳 사례 보고 배우기'),
    '자동화': (1, 'AI·프로그램이 대신하기'), '구현': (1, '만들기'), '고도화': (1, '더 좋게 만들기'), '최적화': (1, '가장 알맞게 맞추기'),
    '디벨롭': (1, '발전시키기'), '얼라인': (1, '방향 맞추기'), '스코프': (1, '범위'), '데드라인': (1, '마감'), '런칭': (1, '출시'),
    '페르소나': (1, '대표 사용자 모습'), '프리셋': (1, '미리 준비한 예시'), '확장성': (1, '앞으로 커질 수 있음'), '병목': (1, '일이 막히는 곳'),
    '국문': (1, '한글'), '영문': (1, '영어'), '규격': (1, '기준'), '시료': (1, '시험용 제품'), '사양': (1, '조건'), '스케줄': (1, '일정'),
    'KPI': (1, '핵심 성과 지표'), 'ROI': (1, '들인 돈 대비 효과'), 'B2B': (1, '기업 대상'), 'B2C': (1, '소비자 대상'),
    '데이터베이스': (1, '정보를 모아 둔 곳'), 'DB': (1, '정보를 모아 둔 곳'), '온보딩': (1, '처음 적응 돕기'), 'UI': (1, '화면'),
    'UX': (1, '사용 경험'), '시연': (1, '직접 보여 주기'), '검증': (1, '맞는지 확인'), '도출': (1, '찾아내기'), '수립': (1, '세우기'),
    '내재화': (1, '우리 것으로 만들기'), '가시화': (1, '눈에 보이게 하기'), '고객사': (1, '고객 회사'), '현업': (1, '실제 일터'),
    # 2: startup and tech words most offices do not use
    'MVP': (2, '첫 버전(MVP)'), 'PoC': (2, '작게 해 보는 시험(PoC)'), '피보팅': (2, '방향 전환'), '피봇': (2, '방향 전환'),
    'PIVOT': (2, '방향 전환'), '마일스톤': (2, '중간 목표'), '프로토타입': (2, '시제품'), '더미 데이터': (2, '연습용 가짜 데이터'),
    '더미데이터': (2, '연습용 가짜 데이터'), 'API': (2, '프로그램끼리 정보를 주고받는 통로(API)'), '파싱': (2, '정보를 읽어 내기'),
    '레거시': (2, '예전부터 쓰던 시스템'), '스키마': (2, '데이터 구조'), '파이프라인': (2, '처리 순서'), '배포': (2, '공개하기'),
    '워크플로우': (2, '일의 흐름'), '워크플로': (2, '일의 흐름'), '정합성': (2, '값이 서로 맞는지'), '전처리': (2, '미리 다듬기'),
    '매핑': (2, '알맞은 칸에 연결'), '구조화': (2, '표로 정리'), '비정형': (2, '모양이 제각각인'), 'DX': (2, '디지털 전환'),
    'TO-BE': (2, '바뀐 뒤 모습'), 'AS-IS': (2, '지금 모습'), 'DRI': (2, '책임자'), 'SaaS': (2, '인터넷으로 쓰는 프로그램'),
    '애자일': (2, '짧게 만들고 자주 고치는 방식'), '스프린트': (2, '짧은 작업 기간'), '백로그': (2, '할 일 목록'),
    '페인 포인트': (2, '불편한 점'), '페인포인트': (2, '불편한 점'), '퍼널': (2, '단계별로 줄어드는 흐름'), '코호트': (2, '같은 시기 묶음'),
    'MAU': (2, '한 달 사용자 수'), 'DAU': (2, '하루 사용자 수'), '할루시네이션': (2, 'AI가 지어낸 틀린 답'),
    '프롬프트': (2, 'AI에게 하는 요청 글'), '리텐션': (2, '다시 쓰는 비율'), '암묵지': (2, '적혀 있지 않은 노하우'),
    'CSV': (2, '표 파일(CSV)'), 'XLSX': (2, '엑셀 파일'), '헤더': (2, '표 제목 줄'), '엔드포인트': (2, '연결 주소'),
    # 3: specialist words
    'RAG': (3, '자료를 찾아 보고 답하는 AI'), 'OCR': (3, '사진 속 글자 읽기'), 'LLM': (3, 'ChatGPT 같은 AI'),
    '임베딩': (3, '글을 숫자로 바꾸기'), '파인튜닝': (3, 'AI 추가 학습'), '벡터 DB': (3, 'AI 검색용 저장소'),
    'FDE': (3, '현장 문제를 푸는 개발자(FDE)'), 'ARPU': (3, '사용자 1명당 매출'), 'CAC': (3, '고객 1명을 데려오는 비용'),
    'LTV': (3, '고객 1명이 쓰는 총 금액'), 'MCP': (3, 'AI와 도구를 잇는 규칙'), '에이전트': (3, '스스로 일을 이어 하는 AI'),
    'NPS': (3, '추천 의향 점수'), 'OKR': (3, '목표와 핵심 결과'), 'GTM': (3, '시장에 내놓는 계획'), 'PMF': (3, '시장이 원하는 제품인지'),
    'TAM': (3, '전체 시장'), 'SAM': (3, '유효 시장'), 'SOM': (3, '수익 시장'), 'SLA': (3, '서비스 약속 수준'),
}
KNOWN = {'AI', 'PPT', 'PDF', 'IT', 'CEO', 'TV', 'SNS', 'PC', 'OK', 'QR', 'URL', 'Q', 'A', 'HR', 'PR', 'USB', 'ID', 'PW',
         'OS', 'APP', 'MAX', 'MIN', 'VS', 'NO', 'YES', 'FAQ', 'TOP', 'BEST', 'NEW', 'MBTI', 'SW', 'HW', 'R', 'D',
         'PART', 'STEP', 'TIP', 'TIPS', 'NOTE', 'GOAL', 'KEY', 'SUMMARY', 'INDEX', 'AGENDA', 'INTRO', 'END', 'THE', 'AND',
         'ROUND', 'TEAM', 'ASK', 'MARKET', 'PROBLEM', 'SOLUTION', 'TRACTION', 'ROADMAP', 'BEFORE', 'AFTER', 'NOW', 'NEXT'}


def _occurrences(text, term):
    if re.fullmatch(r'[A-Za-z][A-Za-z0-9\-]*', term):
        return list(re.finditer(rf'(?<![A-Za-z0-9]){re.escape(term)}(?![A-Za-z0-9])', text))
    return list(re.finditer(re.escape(term), text))


def _explained(text, m):
    """"첫 버전(MVP)", "MVP(첫 버전)", "노하우(암묵지)": the word comes with its meaning."""
    after, before = text[m.end():m.end() + 3], text[max(0, m.start() - 2):m.start()]
    return bool(re.match(r'\s?[(（]\s?[가-힣]', after) or (re.search(r'[가-힣][(（]$', before) and text[m.end():m.end() + 1] in ')）'))


def _slides(path):
    """[(visible text, notes)] in order. HTML: the text nodes of each slide (no scripts, styles or notes)."""
    path = Path(path)
    if path.suffix.lower() == '.pptx':
        from .html_delivery import load
        return [(s['text'], s['notes']) for s in load(path)]
    page = path.read_text(encoding='utf-8')
    out = []
    for sec in re.findall(r'<section\b.*?</section>', page, re.S):
        notes = ' '.join(_html.unescape(n) for n in re.findall(r'<aside data-notes>(.*?)</aside>', sec, re.S))
        body = re.sub(r'<aside data-notes>.*?</aside>|<script\b.*?</script>|<style\b.*?</style>|<svg\b.*?</svg>', ' ', sec, flags=re.S)
        body = _html.unescape(re.sub(r'<br\s*/?>', ' ', body))
        out.append((' '.join(re.sub(r'<[^>]+>', ' ', body).split()), notes))
    return out


def find(path, level=0):
    """[{term, plain, where: [(slide, '장'|'노트')], first: (slide, where, context), kind}] harder than the level."""
    slides = _slides(path)
    found = {}
    for term, (difficulty, plain) in GLOSSARY.items():
        if difficulty <= level:
            continue
        hits, first, explained = [], None, False
        for n, (vis, notes) in enumerate(slides, 1):
            for where, text in (('장', vis), ('노트', notes)):
                for m in _occurrences(text, term):
                    if first is None:
                        first = (n, where, text[max(0, m.start() - 16):m.end() + 16].strip())
                        explained = _explained(text, m)
                    hits.append((n, where))
        if hits and not explained:
            found[term] = {'term': term, 'plain': plain, 'where': hits, 'first': first, 'kind': '용어', 'difficulty': difficulty}
    # longer glossary words own their text: 더미 데이터 is not also listed as 데이터베이스 parts and the like
    for t in list(found):
        if any(t != o and t in o and found[o]['where'] == found[t]['where'] for o in found):
            del found[t]
    if level <= 1:
        seen = set()
        for n, (vis, notes) in enumerate(slides, 1):
            for where, text in (('장', vis), ('노트', notes)):
                for m in re.finditer(r'(?<![A-Za-z0-9])[A-Z]{2,6}(?![A-Za-z0-9])', text):
                    ab = m.group()
                    if ab in KNOWN or ab in GLOSSARY or ab in seen:
                        continue
                    seen.add(ab)
                    if not _explained(text, m):
                        found[ab] = {'term': ab, 'plain': '', 'where': [(n, where)], 'kind': '약어',
                                     'first': (n, where, text[max(0, m.start() - 16):m.end() + 16].strip()), 'difficulty': 2}
                    for k, (v2, n2) in enumerate(slides[n:], n + 1):  # every later place it appears
                        for w2, t2 in (('장', v2), ('노트', n2)):
                            if ab in found and _occurrences(t2, ab):
                                found[ab]['where'].append((k, w2))
    if level == 0:
        phrases = {}
        for n, (vis, _) in enumerate(slides, 1):
            for m in re.finditer(r'(?<![\w./@-])([A-Za-z][a-z]+(?: [A-Za-z][a-z]+)+)(?![\w./@-])', vis):
                phrases.setdefault(m.group(1), []).append((n, '장'))
        for ph, where in phrases.items():
            found[ph] = {'term': ph, 'plain': '', 'where': where, 'kind': '영어 표현', 'difficulty': 1,
                         'first': (where[0][0], '장', ph)}
    return list(found.values()), len(slides)


def _where(hits):
    vis = sorted({n for n, w in hits if w == '장'})
    notes = sorted({n for n, w in hits if w == '노트'})
    parts = []
    if vis:
        parts.append('장 ' + '·'.join(f'S{n}' for n in vis[:6]) + (f' 외 {len(vis) - 6}' if len(vis) > 6 else ''))
    if notes:
        parts.append('노트 ' + '·'.join(f'S{n}' for n in notes[:6]) + (f' 외 {len(notes) - 6}' if len(notes) > 6 else ''))
    return ' · '.join(parts)


def report(path, level=0, out=None):
    items, total = find(path, level)
    path = Path(path)
    head = f'쉬운 말 점검 · {path.name} · 청중 {LEVELS.get(level, level)} · {total}장'
    if not items:
        return head + '\n어려운 말을 찾지 못했습니다. 그래도 리허설에서 처음 듣는 사람에게 한번 들려 보세요.'
    order = {'용어': 0, '약어': 1, '영어 표현': 2}
    items.sort(key=lambda x: (order[x['kind']], -len(x['where'])))
    lines = [head, f'어려운 말 {len(items)}개 (장표 {sum(1 for x in items for _, w in x["where"] if w == "장")}곳 · '
             f'노트 {sum(1 for x in items for _, w in x["where"] if w == "노트")}곳)']
    for kind in ('용어', '약어', '영어 표현'):
        group = [x for x in items if x['kind'] == kind]
        if not group:
            continue
        lines.append({'용어': '\n[용어] 쉬운 말로 바꾸거나 처음 나올 때 풀어 주세요',
                      '약어': '\n[약어] 처음 나올 때 풀어 쓰세요 ("월간 사용자 수(MAU)")',
                      '영어 표현': '\n[영어 표현] 한국어로 바꾸세요(제품·서비스 이름이면 그대로)'}[kind])
        for x in group:
            n, where, ctx = x['first']
            plain = f' → {x["plain"]}' if x['plain'] else ''
            lines.append(f'- {x["term"]} ({_where(x["where"])}) "{ctx}"{plain}')
    tsv = Path(out) if out else path.with_name(path.stem + '.plain.tsv')
    rows = ['# 쓸 말을 고치세요. 빈칸이면 그 줄은 건너뜁니다. scope: all(모두 바꿈) 또는 first(처음 한 곳만, 풀어 쓰기에)']
    for x in items:
        scope = 'first' if x['plain'].endswith(f'({x["term"]})') else 'all'
        rows.append(f'{x["term"]}\t{x["plain"]}\t{scope}')
    tsv.write_text('\n'.join(rows) + '\n', encoding='utf-8')
    lines.append(f'\n→ {tsv.name}에 바꿀 말을 적었습니다. 뜻이 맞는지 보고 고친 뒤: pptkit html plain {path.name} --apply {tsv.name}')
    lines.append('제품·서비스 이름(우리 서비스 이름, 쓴 AI 도구 이름)은 바꾸지 말고 처음 나올 때 무엇인지 한 번 설명하세요.')
    return '\n'.join(lines)


def _particle(word, particle):
    from .numvars import josa
    spoken = re.sub(r'\)$', '', word).split('(')[-1] if word.endswith(')') else word
    return josa(spoken, particle)


def _replace_text(text, term, plain, budget):
    """text with term -> plain (budget: how many are left to replace, None for all); returns (text, count)."""
    latin = re.fullmatch(r'[A-Za-z][A-Za-z0-9\-]*', term)
    pat = (rf'(?<![A-Za-z0-9]){re.escape(term)}(?![A-Za-z0-9])' if latin else re.escape(term)) + r'(으로|로|을|를|이|가|은|는|과|와)?'
    done = 0

    def swap(m):
        nonlocal done
        if budget is not None and done >= budget:
            return m.group(0)
        start = m.string[max(0, m.start() - 1):m.start()]
        if start == '(' or m.string[m.end() - len(m.group(1) or ''):m.end() - len(m.group(1) or '') + 1] == '(':
            return m.group(0)  # already explained here
        done += 1
        particle = m.group(1)
        return plain + (_particle(plain, particle) if particle else '')

    return re.sub(pat, swap, text), done


def apply(path, tsv, out=None):
    path = Path(path)
    if path.suffix.lower() != '.html':
        raise ValueError('--apply는 HTML 덱에 씁니다(PPT만 있으면 pptkit html changes로 옮긴 뒤).')
    pairs = []
    for line in Path(tsv).read_text(encoding='utf-8').splitlines():
        if not line.strip() or line.startswith('#'):
            continue
        cols = line.split('\t')
        if len(cols) >= 2 and cols[0].strip() and cols[1].strip():
            pairs.append((cols[0].strip(), cols[1].strip(), (cols[2].strip() if len(cols) > 2 else 'all') or 'all'))
    page = path.read_text(encoding='utf-8')
    parts = re.split(r'(<[^>]+>)', page)
    skip, counts = None, {}
    for term, plain, scope in sorted(pairs, key=lambda p: -len(p[0])):
        left = 1 if scope == 'first' else None
        skip = None
        for i, part in enumerate(parts):
            if part.startswith('<'):
                tag = re.match(r'<\s*(/?)\s*(\w+)', part)
                if tag and tag.group(2).lower() in ('script', 'style', 'svg', 'title'):
                    skip = None if tag.group(1) else tag.group(2).lower()
                continue
            if skip or not part.strip():
                continue
            raw = _html.unescape(part)
            new, n = _replace_text(raw, term, plain, left)
            if n:
                parts[i] = _html.escape(new, quote=False)
                counts[term] = counts.get(term, 0) + n
                if left is not None:
                    left -= n
                    if left <= 0:
                        break
    result = ''.join(parts)
    target = Path(out) if out else path
    if not out:
        path.with_suffix(path.suffix + '.bak').write_text(page, encoding='utf-8')
    target.write_text(result, encoding='utf-8')
    lines = [f'쉬운 말 {sum(counts.values())}곳 바꿈 → {target.name}' + ('' if out else f' (이전: {path.name}.bak)')]
    lines += [f'  {t} → {p} {counts.get(t, 0)}곳' for t, p, _ in pairs]
    missing = [t for t, _, _ in pairs if not counts.get(t)]
    if missing:
        lines.append('찾지 못한 말: ' + ', '.join(missing))
    lines.append('바뀐 문장이 어색하지 않은지 미리보기와 노트에서 읽어 보세요(pptkit html preview, pptkit html delivery).')
    return '\n'.join(lines)
