"""`pptkit html portfolio <kind>`: the pages a job or freelance portfolio is made of, as editable fragments.

stats    at a glance: "40회|사용성 테스트|직접 설계·진행", 2-5 numbers as large as their columns allow
compare  before and after: "이전|제목|이미지|줄; 줄", "이후|…", metrics "이름|이전값|이후값" (the change is computed)
quote    what colleagues said: "인용문|이름|관계", 1-3
profile  who: "이름|직무|한 줄 소개", then "연락처|…; …", "강점|…; …", "도구|Figma; SQL", "사진|photo.jpg"
career   when and where: "기간|조직|역할[|성과; 성과]", newest first, total years counted
skills   how well: "분류|스킬|수준 1-5 (또는 %, 상·중·하)[|근거]", with the evidence beside each level
case     one project: "프로젝트|한 줄 요약", meta (기간·역할·팀·기여도·도구·소속·링크), then 문제 / 접근 / 결과 / 배운 점
projects the index: "프로젝트|기간·역할|핵심 성과[|이미지 경로[|링크]]" as cards

The checks are the ones reviewers make: a result with no number, a team project with no share of the work,
every skill at the top level, a career with gaps or overlaps. Contact lines, case links and project links open when
clicked in the slide show and in the PDF (data-href).
"""
import math
import re
from datetime import date
from html import escape
from pathlib import Path

from .html_diagrams import _icon
from .html_frameworks import (INK, MUTED, _amount, _box, _bullets, _dot, _ink, _mix, _parse, _text, _wrap)

KINDS = ('profile', 'stats', 'career', 'skills', 'projects', 'case', 'compare', 'quote')
LEVEL = {'최상': 5, '상': 5, '중상': 4, '중': 3, '중하': 2, '하': 2, '상급': 5, '중급': 3, '초급': 2, '입문': 1, '전문가': 5, '능숙': 4,
         '숙련': 4, '보통': 3, 'expert': 5, 'advanced': 4, 'intermediate': 3, 'beginner': 2, 'high': 5, 'mid': 3, 'low': 2}
LEVEL_WORDS = {5: '이끌 수 있음', 4: '혼자 실무', 3: '도움 받아 실무', 2: '학습 중', 1: '입문'}
META = ('기간', '역할', '팀', '기여도', '도구', '소속', '고객', '규모', '링크')
STORY = (('문제', 'Problem'), ('접근', 'Approach'), ('결과', 'Result'), ('배운 점', 'Learning'))
CONTACT_BRANDS = ('github', 'behance', 'notion', 'velog', 'tistory', 'dribbble', 'medium', 'gitlab')  # Simple Icons slugs
CONTACT_ICONS = (('@', 'mail'), ('linkedin', 'briefcase-business'), ('010', 'phone'), ('+82', 'phone'), ('blog', 'pen-line'),
                 ('http', 'link'))


def _key(s):
    return re.sub(r'[^0-9a-z가-힣]', '', str(s).lower())


def _logo(name):
    """A logo only when Simple Icons has exactly this tool (Slack is not Slackware, SQL is not SQLite)."""
    try:
        from .html_parts import brand_find, brand_set
    except Exception:
        return None
    for slug in brand_find(name, 5):
        if _key(slug) == _key(name) or _key(brand_set()[slug]['title']) == _key(name):
            return slug
    return None


def _tools(names, x, y, w, accent, size=26):
    """Tools as a row of logos (when the exact tool has one) and name chips, wrapping within w."""
    from .html_parts import brand_set, brand_svg
    out, cx, cy = [], x, y
    for name in names:
        slug = _logo(name)
        cw = size + 8 + len(name) * 7.5 + 18 if slug else len(name) * 7.5 + sum(6 for c in name if ord(c) > 127) + 24
        if cx + cw > x + w and cx > x:
            cx, cy = x, cy + size + 10
        out.append(_box(cx, cy, cw, size + 4, _mix('#FFFFFF', accent, 0.08), (size + 4) / 2))
        if slug:
            b = brand_set()[slug]
            out.append(f'<i data-pptx="brand" data-brand="{slug}" data-color="#{b["hex"]}" title="{escape(b["title"])}" '
                       f'style="position:absolute;left:{cx + 6:.0f}px;top:{cy + 4:.0f}px;width:{size - 4:.0f}px;height:{size - 4:.0f}px;'
                       f'display:block">{brand_svg(slug)}</i>')
            out.append(_text(cx + size + 6, cy, cw - size - 12, size + 4, name, 13, INK, True))
        else:
            out.append(_text(cx + 10, cy, cw - 20, size + 4, name, 13, INK, True, 'center'))
        cx += cw + 8
    return out, cy + size + 4 - y


def _href(line):
    """The address a contact or link line opens: an e-mail, a phone number, or a web address (https added)."""
    t = str(line).strip()
    m = re.search(r'[\w.+-]+@[\w-]+\.[\w.]+', t)
    if m and '/' not in t:
        return 'mailto:' + m.group(0)
    if re.fullmatch(r'[+\d][\d\s\-()]{7,}', t):
        return 'tel:' + re.sub(r'[\s()-]', '', t)
    m = re.search(r'(https?://\S+|[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}(?:/\S*)?)', t, re.I)
    if m:
        return m.group(0) if m.group(0).startswith('http') else 'https://' + m.group(0)
    return None


def _linked(fragment, href):
    """data-href on the fragment's first element: clicking it in the slide show or the PDF opens the link."""
    if not href:
        return fragment
    return re.sub(r'data-pptx="(\w+)"', lambda m: f'{m.group(0)} data-href="{escape(href, quote=True)}"', fragment, count=1)


# Text that sits on the slide itself takes FG / FG2 and is read against GROUND; text on a card or tint keeps INK / MUTED,
# because cards stay light. portfolio(background='dark') switches the three for a dark slide (product, inverse).
LIGHT = (INK, MUTED, '#F2F0E9')  # the editorial paper: the darker of the light grounds, so white passes too
DARK = ('#F5F5F2', '#B5BAB3', '#20221F')  # the lighter of the dark grounds (inverse ink; product night is darker)
FG, FG2, GROUND = LIGHT


def _readable(color, need=4.6):
    """The accent moved toward the text colour (darker on light slides, lighter on dark ones) just enough to read at
    `need` against the slide."""
    from .html_frameworks import _contrast
    for t in (0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7):
        c = _mix(color, FG, t)
        if _contrast(c, GROUND) >= need:
            return c
    return FG


def _card(color, need=4.6):
    """A colour for marks and words on a light card or tint, whatever the slide: moved toward ink until it reads at
    `need` (cards stay light on dark slides too)."""
    from .html_frameworks import _contrast
    for t in (0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7):
        c = _mix(color, INK, t)
        if _contrast(c, '#F2F0E9') >= need:
            return c
    return INK


def _solid(color):
    """A fill for white text: the accent darkened toward ink until white reads at 4.6:1."""
    from .html_frameworks import _contrast
    for t in (0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6):
        c = _mix(color, INK, t)
        if _contrast(c, '#FFFFFF') >= 4.6:
            return c
    return INK


def _est(text, size):
    """Width of one line of text, the way Pretendard sets Korean and Latin."""
    return sum(size * (0.58 if ord(c) < 128 else 0.98) for c in str(text))


def _months(period):
    """'2023.03–현재' -> ((2023, 3), (now), months). Dates are year[.month] in any of 2023.03, 2023-03, 2023/3, 2023년 3월;
    '현재', '재직', '진행' mean now. A year with no month starts in January and ends in December. None when unreadable;
    ValueError when the end comes before the start."""
    text = str(period).strip()
    dates = [(int(y), int(m) if m else None)
             for y, m in re.findall(r'((?:19|20)\d{2})(?:\s*[.\-/년]\s*(\d{1,2})(?!\d)\s*월?)?', text)]
    dates = [(y, m) for y, m in dates if m is None or 1 <= m <= 12]
    now = re.search(r'현재|재직|진행|now|present', text, re.I)
    if not dates:
        return None
    t = date.today()
    a = (dates[0][0], dates[0][1] or 1)
    if len(dates) > 1:
        b = (dates[1][0], dates[1][1] or 12)
    elif now:
        b = (t.year, t.month)
    else:  # one date: that month, or that whole year
        b = (dates[0][0], dates[0][1] or 12)
    months = (b[0] - a[0]) * 12 + b[1] - a[1] + 1
    if months < 1:
        raise ValueError(f'career 기간의 끝이 시작보다 앞섭니다: {period}')
    return a, b, months


def _span(months):
    y, m = divmod(max(months, 0), 12)
    return ' '.join(x for x in ((f'{y}년' if y else ''), (f'{m}개월' if m else '')) if x) or '1개월'


GUIDE = {
    'profile': ('인적사항·연락처·강점·도구 한 장', ['김하늘|프로덕트 디자이너|데이터로 사용 흐름을 고치는 디자이너',
                '연락처|haneul@example.com; github.com/haneul', '강점|사용성 테스트 40회; 디자인 시스템 운영', '도구|Figma; SQL; Notion']),
    'stats': ('숫자로 보는 나: 값·무엇·맥락 2~5개를 칸이 허락하는 만큼 크게', ['40회|사용성 테스트|직접 설계·진행',
              '+18%p|가입 완료율 개선|핀테크 A사', '120개|디자인 시스템 컴포넌트|3개 제품에 적용']),
    'career': ('경력 연표(최근 순, 총 경력·재직 기간 자동 계산, 회사마다 대표 성과 숫자, 공백·겹침 확인)',
               ['2023.03–현재|핀테크 A사|프로덕트 디자이너|가입 전환율 +18%', '2021.01–2023.02|커머스 B사|UX 디자이너|장바구니 이탈 -12%p']),
    'skills': ('숙련도와 근거(1-5, %, 상·중·하)', ['디자인|Figma|5|디자인 시스템 2개 구축', '데이터|SQL|3|대시보드 쿼리 작성']),
    'case': ('프로젝트 사례 한 장: 메타(기간·역할·팀·기여도·도구·링크) → 문제·접근·결과·배운 점',
             ['가입 흐름 개편|7단계 가입을 3단계로', '기간|2023.04–09', '역할|리드 디자이너', '팀|4명', '기여도|60%',
              '문제|가입 완료율 41%', '접근|퍼널 분석; 테스트 12회', '결과|가입 완료율 +18%p; 문의 -320건']),
    'compare': ('개선 전후 비교: 화면·설명 두 칸과 지표(변화율은 계산), --frame phone|browser',
                ['이전|7단계 가입|before.png|본인 인증에서 이탈 52%', '이후|3단계 가입|after.png|인증은 첫 송금 때', '가입 완료율|41%|59%']),
    'quote': ('함께 일한 사람의 말 1~3개(실제로 받은 말을 허락받고)', ['결정이 빨라집니다|박서준|핀테크 A사 PM']),
    'projects': ('프로젝트 목록 카드(이미지에는 성과 배지, 이미지가 없으면 숫자 타일, 링크)', ['가입 흐름 개편|2023 · 리드|완료율 +18%p|shots/signup.png|example.com/signup',
                                            '디자인 시스템|2022 · 공동 리드|컴포넌트 120개']),
}


def guide():
    lines = ['포트폴리오 부품(pptkit html portfolio <종류> "항목" ...). 작성 기준: references/portfolio.md']
    for kind in KINDS:
        what, example = GUIDE[kind]
        lines.append(f'  {kind:9}{what}')
        lines.append('           예: pptkit html portfolio ' + kind + ' ' + ' '.join(f'"{e}"' for e in example))
    lines.append('항목이 길면 한 줄에 하나씩 적은 .txt/.md 파일 경로 하나를 주세요. 시작 파일: pptkit html init my.html --design portfolio')
    return '\n'.join(lines)


def items_from_file(path):
    """One item per non-empty line of a text file ('#' lines and list markers dropped), read in any Korean encoding."""
    from .textio import read
    out = []
    for line in read(path).splitlines():
        line = re.sub(r'^\s*(?:[-*+]|\d+[.)])\s+', '', line).strip()
        if line and not line.startswith('#'):
            out.append(line)
    return out


def portfolio(kind, items, left=64, top=170, width=1152, height=480, accent='#1F3A68', frame='none', background='light'):
    """One portfolio part. background 'dark' draws for a dark slide (the product design, an inverse divider)."""
    global FG, FG2, GROUND
    FG, FG2, GROUND = DARK if background == 'dark' else LIGHT
    try:
        out = _portfolio(kind, items, left, top, width, height, accent, frame)
    finally:
        FG, FG2, GROUND = LIGHT
    return out.replace(' -->', '; on a dark slide -->', 1) if background == 'dark' else out


def _portfolio(kind, items, left, top, width, height, accent, frame):
    if kind not in KINDS:
        raise ValueError(f'portfolio 종류는 {", ".join(KINDS)} 중 하나입니다.')
    if not items:
        raise ValueError('항목을 하나 이상 주세요.')
    from .html_frameworks import _contrast
    if _contrast(accent, GROUND) < 3:  # a light accent on paper, a dark one on a dark slide: moved until marks and numbers read
        accent = _readable(accent, 3.2)
    if kind == 'compare':
        return _compare(items, left, top, width, height, accent, frame)
    return {'profile': _profile, 'stats': _stats, 'career': _career, 'skills': _skills, 'case': _case, 'projects': _projects,
            'quote': _quote}[kind](items, left, top, width, height, accent)


def _profile(items, left, top, width, height, accent):
    head = [p.strip() for p in str(items[0]).split('|')] + ['', '']
    if not head[0]:
        raise ValueError('profile 첫 항목은 "이름|직무|한 줄 소개"입니다(이름이 비어 있음).')
    blocks, contact, tools, photo = [], [], [], None
    for item in items[1:]:
        title, lines = _parse(item)
        name = (title or '').strip()
        if name in ('연락처', 'contact'):
            contact = lines
        elif name in ('도구', '툴', 'tools'):
            tools = lines
        elif name in ('사진', 'photo'):
            photo = lines[0] if lines else None
        else:
            blocks.append((name or '강점', lines))
    lw = max(width * 0.32, min(260, width * 0.45))
    out = [f'<!-- portfolio profile: {head[0]}; {len(blocks)} blocks, {len(tools)} tools -->',
           _box(left, top, lw, height, _mix('#FFFFFF', accent, 0.08), 12)]
    d = min(128, lw * 0.46, height * 0.26)
    cx = left + lw / 2
    if photo:
        out.append(f'<img data-pptx="image" src="{escape(photo)}" alt="{escape(head[0])} 사진" style="position:absolute;'
                   f'left:{cx - d / 2:.0f}px;top:{top + 24:.0f}px;width:{d:.0f}px;height:{d:.0f}px;object-fit:cover;border-radius:50%">')
    else:  # no photo: the initial in a circle, not an empty frame
        out.append(_dot(cx, top + 24 + d / 2, d / 2, accent))
        out.append(_text(cx - d / 2, top + 24, d, d, head[0][:1], round(d * 0.36), _ink(accent), True, 'center'))
    y = top + 36 + d
    out.append(_text(left + 16, y, lw - 32, 36, head[0], 26, INK, True, 'center'))
    out.append(_text(left + 16, y + 38, lw - 32, 22, head[1], 15, _card(_mix(accent, INK, 0.3)), True, 'center'))
    y += 72
    if len(contact) > 4:
        out[0] = out[0].replace(' -->', f'; check: 연락처 4개까지(생략: {", ".join(contact[4:])}) -->', 1)
    contact = contact[:4]
    cy0 = top + height - 18 - 28 * len(contact)  # contacts sit at the foot of the card, where a reader looks for them
    if head[2] and cy0 - y >= 40:
        out.append(_wrap(left + 20, y, lw - 40, cy0 - y - 12, f'“{head[2]}”', (16, 15, 14, 13), INK, False, 'center'))
    for k, line in enumerate(contact):
        cy = cy0 + k * 28
        low = line.lower()
        slug = None if '@' in low and '/' not in low else next((b for b in CONTACT_BRANDS if b in low), None)
        if slug:
            from .html_parts import brand_set, brand_svg
            out.append(f'<i data-pptx="brand" data-brand="{slug}" '
                       f'data-color="#{brand_set()[slug]["hex"]}" '
                       f'title="{escape(brand_set()[slug]["title"])}" style="position:absolute;left:{left + 20:.0f}px;'
                       f'top:{cy + 3:.0f}px;width:18px;height:18px;display:block">{brand_svg(slug)}</i>')
        else:
            out.append(_icon(left + 20, cy + 3, 18, next((v for key, v in CONTACT_ICONS if key in low), 'link'),
                             _card(_mix(accent, INK, 0.2), 3.2)))
        out.append(_linked(_text(left + 46, cy, lw - 58, 24, line, 13, INK), _href(line)))
    gx, gw, gap = left + lw + 20, width - lw - 20, 16
    card = _mix('#FFFFFF', accent, 0.04)  # a whisper of the accent: sits on white and on the editorial paper alike
    th = 0
    if tools:  # a strip as tall as its chips, at the foot; the blocks take the rest
        _, chip_h = _tools(tools, 0, 0, gw - 32, accent)
        th = min(height, 60 + chip_h + 16) if blocks else height
    from .html_frameworks import _block
    icons = {'강점': 'sparkles', '관심': 'heart', '학력': 'graduation-cap', '자격': 'award', '수상': 'trophy', '언어': 'languages',
             '경력': 'briefcase-business', '활동': 'users'}
    if blocks:
        cols = 3 if len(blocks) > 4 and gw >= 600 else 2 if len(blocks) > 1 and gw >= 380 else 1
        rows = math.ceil(len(blocks) / cols)
        area = height - (th + gap if tools else 0)
        bw, bh = (gw - gap * (cols - 1)) / cols, (area - gap * (rows - 1)) / rows
        for n, (name, lines) in enumerate(blocks):
            x, y0 = gx + (n % cols) * (bw + gap), top + (n // cols) * (bh + gap)
            last_row = n // cols == rows - 1
            w = gw - (n % cols) * (bw + gap) if n == len(blocks) - 1 and last_row else bw  # the last block takes what is left of its row
            out.append(_block(x, y0, w, bh, name, lines, _card(accent, 3.2), card, icon=icons.get(name, 'circle-dot')))
    if tools:
        y0 = top + height - th
        out.append(_box(gx, y0, gw, th, card, 10))
        out.append(_icon(gx + 16, y0 + 17, 26, 'wrench', _card(accent, 3.2)))
        out.append(_text(gx + 52, y0 + 14, gw - 64, 34, '도구', 17, INK, True))
        chips, _ = _tools(tools, gx + 16, y0 + 60, gw - 32, accent)
        out += chips
    return '\n'.join(out)


def _career(items, left, top, width, height, accent):
    rows = []
    for item in items:
        p = [x.strip() for x in str(item).split('|')] + ['', '', '']
        span = _months(p[0])
        if not span:
            raise ValueError(f'career 기간은 "2023.03–현재"처럼 씁니다: {item}')
        rows.append({'period': p[0], 'org': p[1], 'role': p[2], 'wins': [w.strip() for w in p[3].split(';') if w.strip()], 'span': span})
    rows.sort(key=lambda r: r['span'][1], reverse=True)  # the newest at the top
    total = sum(r['span'][2] for r in rows)
    issues = []
    for a, b in zip(rows, rows[1:]):  # a is newer than b
        gap = (a['span'][0][0] - b['span'][1][0]) * 12 + a['span'][0][1] - b['span'][1][1] - 1
        if gap >= 3:
            issues.append(f'{b["org"]}→{a["org"]} 사이 {gap}개월 공백(이유를 학업·창업·휴식처럼 한 줄 적어 두면 질문이 줄어듭니다)')
        elif gap < -1:
            issues.append(f'{b["org"]}·{a["org"]} {-gap}개월 겹침')
    out = [f'<!-- portfolio career: {len(rows)} role{"s" if len(rows) != 1 else ""}, {_span(total)}{"; check: " + ", ".join(issues) if issues else ""} -->',
           _text(left, top, 160, 24, f'총 경력 {_span(total)}', 15, _mix(accent, FG, 0.25), True)]
    bx, bw = left + 168, width - 168  # tenure at a glance: one bar, oldest to newest, each role as long as it lasted
    x = bx
    for k, r in enumerate(reversed(rows)):
        sw = bw * r['span'][2] / max(total, 1) - (3 if k < len(rows) - 1 else 0)
        newest = k == len(rows) - 1
        out.append(_box(x, top + 8, max(sw, 2), 10, accent if newest else _mix('#FFFFFF', accent, 0.25 + 0.35 * k / max(len(rows) - 1, 1)), 3))
        if sw >= _est(r['org'], 12) + 6:
            out.append(_text(x, top + 22, sw, 18, r['org'], 12, FG if newest else FG2, newest))
        x += sw + 3
    lx = left + 168
    body = top + 64
    mw = 210 if width >= 760 else 0  # the headline number of each role, read down the right edge
    for r in rows:  # the first win with a figure becomes the role's headline; the rest stay as bullets
        hit = next((w for w in r['wins'] if _number(w)), None) if mw else None
        r['head'] = _number(hit) if hit else None
        r['rest'] = [w for w in r['wins'] if w is not hit]
    tw = width - 192 - (mw + 24 if mw else 0)
    for r in rows:  # a role too long to sit beside the company goes under it
        ow = min(_est(r['org'], 20) + 10, tw * 0.6)
        r['ow'], r['under'] = ow, _est(r['role'], 14) > tw - ow - 16
    avail = height - 64
    floor = [48 + (20 if r['under'] else 0) for r in rows]  # period, company and role: never dropped
    if sum(floor) > avail:
        fit = 0
        while fit < len(rows) and sum(floor[:fit + 1]) <= avail:
            fit += 1
        raise ValueError(f'career는 이 높이({height:.0f}px)에 {fit}개까지 들어갑니다. 오래된 경력은 "2015.01–2018.12|이전 경력 3곳|…" '
                         '한 줄로 묶거나 부록으로 옮기세요.')
    need = [max(f + 22 * len(r['rest']), 84 if r['head'] else 0) for f, r in zip(floor, rows)]
    unit = min(1.6, avail / max(sum(need), 1))  # a short career spreads out a little, a long one packs tighter
    if unit < 1:  # packed: every row keeps its company line, the spare height goes to bullets in proportion
        spare = avail - sum(floor)
        share = [22 * len(r['rest']) for r in rows]
        need = [f + min(s_, spare * s_ / max(sum(share), 1)) for f, s_ in zip(floor, share)]
        unit = 1.0
    cut = 0
    ends = []
    y = body
    for k, r in enumerate(rows):
        h = need[k] * unit
        ends.append(y + 11)
        out.append(_text(left, y, 150, 22, r['period'], 13, FG2, True, 'right'))
        out.append(_text(left, y + 20, 150, 18, _span(r['span'][2]), 12, FG2, False, 'right'))
        ow = r['ow']
        out.append(_text(lx + 24, y - 2, ow, 28, r['org'], 20, FG, True))
        if r['under']:
            out.append(_wrap(lx + 24, y + 28, tw, 20, r['role'], (14, 13, 12), _mix(accent, FG, 0.3), True))
        else:
            out.append(_text(lx + 24 + ow + 12, y + 2, tw - ow - 12, 22, r['role'], 14, _mix(accent, FG, 0.3), True))
        by = y + 32 + (20 if r['under'] else 0)
        room = int((y + h - by - 4) / 17.4)  # whole lines at the smallest size
        keep = [w for w in r['rest']][:max(room, 0)]
        cut += len(r['rest']) - len(keep)
        if keep:
            out.append(_bullets(lx + 24, by, tw, max(y + h - by - 4, 18), keep, FG2, sizes=(14, 13, 12)))
        if r['head']:
            big, label = r['head']
            mx = left + width - mw
            out.append(_text(mx, y - 6, mw, 40, big, 32 if _est(big, 32) <= mw else 26, accent if k == 0 else FG, True, 'right'))
            if h >= 76 and label:  # a packed row keeps the number, not its label
                out.append(_wrap(mx, y + 38, mw, 36, label, (13, 12), FG2, False, 'right'))
        y += h
    if cut:  # said in the first line, where the other checks are
        out[0] = out[0].replace(' -->', f'; check: 높이가 모자라 성과 {cut}줄 생략(오래된 경력을 묶거나 --height를 키우세요) -->', 1)
    out.insert(2, _box(lx - 1, ends[0], 2, max(ends[-1] - ends[0], 1), _mix('#FFFFFF', accent, 0.35)))  # first dot to last
    for k, e in enumerate(ends):  # the current role filled, the past ones hollow
        out.append(_dot(lx, e, 8 if k else 10, accent if k == 0 else '#FFFFFF', f';border:2.5px solid {accent}'))
    return '\n'.join(out)


def _skills(items, left, top, width, height, accent):
    rows = []
    for item in items:
        p = [x.strip() for x in str(item).split('|')] + ['', '', '']
        raw = p[2].rstrip('%')
        if p[2].lower() in LEVEL:
            level = LEVEL[p[2].lower()]
        else:
            try:
                v = float(raw)
            except ValueError:
                raise ValueError(f'skills 항목은 "분류|스킬|수준(1-5, 10점, %, 상·중상·중·하)[|근거]"입니다: {item}')
            if p[2].endswith('%') or v > 10:
                v /= 20  # a percentage
            elif v > 5:
                v /= 2  # out of 10
            level = max(1, min(5, int(v + 0.5)))  # half up: 4.5 is 5, not banker's 4
        rows.append((p[0] or '역량', p[1], level, p[3]))
    groups = {}
    for g, *rest in rows:
        groups.setdefault(g, []).append(rest)
    tops = sum(1 for _, _, lv, _ in rows if lv == 5)
    bare = [s for _, s, _, why in rows if not why]
    checks = ([f'최고 수준이 {tops}개 중 {tops}개'] if tops == len(rows) and len(rows) >= 3 else []) + \
             ([f'근거 없는 수준 {len(bare)}개(기간·실무 횟수·결과물을 적으세요)'] if bare and len(bare) == len(rows) else [])
    out = [f'<!-- portfolio skills: {len(rows)} in {len(groups)} groups{"; check: " + ", ".join(checks) if checks else ""} -->']
    gap = 24
    cols = min(3, len(groups), max(1, int((width + gap) // 320)))
    cw = (width - gap * (cols - 1)) / cols
    legend = ' · '.join(f'{k} {v}' for k, v in sorted(LEVEL_WORDS.items(), reverse=True) if k >= 2)
    out.append(_text(left, top + height - 20, width, 20, f'수준 {legend}', 12, FG2))
    col_rows = math.ceil(len(groups) / cols)
    gh = (height - 30 - gap * (col_rows - 1)) / col_rows
    most = max(len(v) for v in groups.values())
    for n, (group, skills) in enumerate(groups.items()):
        x0, y = left + (n % cols) * (cw + gap), top + (n // cols) * (gh + gap)
        out.append(_box(x0, y, cw, gh, _mix('#FFFFFF', accent, 0.05), 12))  # a card per group: the column reads as one block
        out.append(_box(x0, y, cw, 4, accent, 2))
        out.append(_text(x0 + 20, y + 16, cw - 80, 26, group, 17, _card(_mix(accent, INK, 0.35)), True))
        out.append(_text(x0 + cw - 60, y + 16, 40, 26, str(len(skills)), 14, MUTED, True, 'right'))
        x, cw_ = x0 + 20, cw - 40
        y += 14
        rh = min(110, (gh - 70) / most)  # the same row height in every card, so rows line up across
        big = rh >= 70  # few skills in a tall column: larger rows instead of empty paper below
        ns, ws, r, step = (17, 14, 7, 21) if big else (15, 12, 6, 18)
        for k, (name, level, why) in enumerate(skills):
            ry = y + 44 + k * rh
            slug = _logo(name)
            tx = x
            if slug:
                from .html_parts import brand_set, brand_svg
                b = brand_set()[slug]
                out.append(f'<i data-pptx="brand" data-brand="{slug}" data-color="#{b["hex"]}" title="{escape(b["title"])}" '
                           f'style="position:absolute;left:{x:.0f}px;top:{ry + 2:.0f}px;width:{ns + 3}px;height:{ns + 3}px;display:block">'
                           f'{brand_svg(slug)}</i>')
                tx = x + ns + 11
            out.append(_text(tx, ry, cw_ - (tx - x) - 5 * step - 6, ns + 8, name, ns, INK, True))
            for d in range(5):  # five dots: the level, read at a glance
                out.append(_dot(x + cw_ - 5 * step + r + d * step, ry + (ns + 8) / 2, r, _card(accent, 3.2) if d < level else '#DDE2E7'))
            if why and rh >= 40:
                out.append(_text(tx, ry + ns + 9, cw_ - (tx - x), ws + 6, why, ws, MUTED))
    return '\n'.join(out)


UNITS = ('개월|시간|%p|%|ms|배|조|억|만|천|명|건|개|일|분|초|원|차|회|종|장|년|주|점|위|곳|권|대|번|줄|쪽|팀|'
         'kg|GB|MB|KB|TB|x|X')  # longer first: 개월 before 개, %p before %
PARTICLE = r'(?:\s?만에|으로|에서|을|를|이|가|은|는|의|로|에|과|와|도)?'  # what "12개를" leaves behind when the figure goes


def _number(line):
    """'전환율 +18%' -> ('+18%', '전환율'): the first figure with its sign, currency and unit becomes the big number, and the
    rest of the line, without the particle that hung on the figure, becomes its label ('' when nothing is left)."""
    m = re.search(rf'(?<![A-Za-z\d.])([+\-−▲▼]?\s*[$₩£€]?\d[\d,]*(?:\.\d+)?\s*(?:년\s*\d+\s*개월|{UNITS})?)({PARTICLE})', line)
    if not m:
        return None
    big = re.sub(r'년(\d)', r'년 \1', re.sub(r'\s+', '', m.group(1)))
    rest = re.sub(r'\s+', ' ', line[:m.start()] + ' ' + line[m.end():]).strip(' ·:,-')
    return big, rest  # '' when the line is the number alone: nothing to repeat under it


def _case(items, left, top, width, height, accent):
    head = [p.strip() for p in str(items[0]).split('|')] + ['']
    meta, story = [], {}
    for item in items[1:]:
        title, lines = _parse(item)
        name = (title or '').strip()
        if name in META:
            meta.append((name, '; '.join(lines)))
        elif name in dict(STORY) or name in ('배운점', '회고'):
            story['배운 점' if name in ('배운점', '회고') else name] = lines
        else:
            story.setdefault(name or '내용', lines)
    metad = dict(meta)
    team = metad.get('팀', '')
    people = sum(int(n) for n in re.findall(r'(\d+)\s*(?:명|인)?', team)) if team else 0
    results = story.get('결과', [])
    numbers = [_number(r) for r in results]
    checks = (['결과 없음'] if not results else ['결과에 숫자 없음'] if not any(numbers) else []) + \
             (['기여도 없음'] if people > 1 and '기여도' not in metad else [])
    out = [f'<!-- portfolio case: {head[0]}{"; check: " + ", ".join(checks) if checks else ""} -->',
           _text(left, top, width * 0.8, 34, head[0], next((z for z in (26, 24, 22, 20) if _est(head[0], z) * 1.08 <= width * 0.8), 18),
                 FG, True).replace('data-pptx="text"', 'data-pptx="text" data-title', 1)]
    if head[1]:
        out.append(_text(left, top + 36, width * 0.8, 24, head[1], 16, FG2))
    body = top + 74
    mw = width * 0.28
    out.append(_box(left, body, mw, height - 74, _mix('#FFFFFF', accent, 0.07), 10))
    room = height - 74 - 32
    def plan(compact):
        hs = []
        for name, value in meta:
            if name == '도구':
                _, ch = _tools([v.strip() for v in value.split(';') if v.strip()], 0, 0, mw - 32, accent, 22)
                hs.append((26 if compact else 30) + ch)
            elif name == '기여도':
                hs.append(52 if compact else 62)
            else:
                one = _est(value, 15) < mw - 36
                hs.append((44 if one else 62) if compact else (54 if one else 72))
        return hs
    compact = sum(plan(False)) > room  # many facts: tighter rows before any is dropped
    heights = plan(compact)
    shown = 0
    while shown < len(meta) and sum(heights[:shown + 1]) <= room:
        shown += 1
    if shown < len(meta):
        out[0] = out[0].replace(' -->', f'; check: 메타 {len(meta) - shown}개 생략({", ".join(n for n, _ in meta[shown:])}): 기간·역할·기여도만 남기세요 -->', 1)
    y = body + 16
    for (name, value), h in zip(meta[:shown], heights):
        out.append(_text(left + 16, y, mw - 32, 16, name, 12, MUTED, True))
        if name == '도구':
            chips, _ = _tools([v.strip() for v in value.split(';') if v.strip()], left + 16, y + 20, mw - 32, accent, 22)
            out += chips
        elif name == '기여도':
            share = _amount(value)
            share = share if share is None or share <= 1 else share / 100
            out.append(_text(left + 16, y + 18, mw - 32, 22, value, 15, INK, True))
            if share is not None:
                out.append(_box(left + 16, y + 44, mw - 32, 6, '#FFFFFF', 3))
                out.append(_box(left + 16, y + 44, max(6, (mw - 32) * min(1, share)), 6, _card(accent, 3.2), 3))
        else:
            out.append(_linked(_wrap(left + 16, y + 18, mw - 32, 44, value, (15, 14, 13), INK, True), _href(value) if name == '링크' else None))
        y += h
    sx = left + mw + 28
    sw = width - mw - 28
    parts = [(k, en, story[k]) for k, en in STORY if k in story] + [(k, '', v) for k, v in story.items() if k not in dict(STORY)]
    weights = [(2.2 if height >= 440 else 1.7) if k == '결과' and any(numbers) else 1 + 0.25 * len(v) for k, _, v in parts]
    avail = height - 74 - 12 * (len(parts) - 1)
    y = body
    for n, ((name, en, lines), wgt) in enumerate(zip(parts, weights)):
        h = avail * wgt / sum(weights)
        out.append(_box(sx, y, 4, h, accent if name == '결과' else _mix('#FFFFFF', accent, 0.4), 2))
        out.append(_text(sx + 16, y, 160, 22, f'{n + 1:02d} {name}', 15, _mix(accent, FG, 0.3), True))
        if en:
            out.append(_text(sx + sw - 160, y, 160, 22, en, 11, FG2, False, 'right'))
        if name == '결과' and any(numbers):
            tiles = [t for t in numbers if t][:3]
            tw = (sw - 16 - 12 * (len(tiles) - 1)) / len(tiles)
            for k, (big, label) in enumerate(tiles):
                tx = sx + 16 + k * (tw + 12)
                out.append(_text(tx, y + 28, tw, 46, big, 36 if h >= 110 else 28, accent, True))
                if label:
                    out.append(_wrap(tx, y + 78, tw, max(h - 84, 18), label, (14, 13, 12), FG))
            rest = [r for r, t in zip(results, numbers) if not t] + [r for r, t in zip(results, numbers) if t][3:]
            if rest and h > 150:
                out.append(_bullets(sx + 16, y + h - 44, sw - 16, 40, rest, FG2, sizes=(13, 12)))
        else:
            out.append(_bullets(sx + 16, y + 28, sw - 16, h - 32, lines, FG, sizes=(16, 15, 14, 13, 12)))
        y += h + 12
    return '\n'.join(out)


def _fitted(image, ratio):
    """A local picture whose shape is far from the card's (a phone screenshot in a wide card) is cropped to the card
    once, into <name>.card-<w>x<h>.<ext> beside it: the top of a tall screen (where its title is), the middle of a
    wide one. object-fit: cover would cut more than half of it, and PowerPoint cannot move a crop window."""
    path = Path(image)
    if not path.is_file():
        return image
    try:
        from PIL import Image
        with Image.open(path) as im:
            w, h = im.size
            if 0.6 <= (w / h) / ratio <= 1.67:  # close enough: cover crops little
                return image
            if w / h < ratio:  # tall: keep the top
                box = (0, 0, w, round(w / ratio))
            else:  # wide: keep the middle
                cw_ = round(h * ratio)
                box = ((w - cw_) // 2, 0, (w - cw_) // 2 + cw_, h)
            out = path.with_name(f'{path.stem}.card-{box[2] - box[0]}x{box[3] - box[1]}{path.suffix}')
            if not out.exists():
                im.crop(box).save(out)
    except Exception:
        return image
    return (Path(image).parent / out.name).as_posix()  # a URL path: forward slashes on Windows too


def _projects(items, left, top, width, height, accent):
    cards = []
    for item in items:
        p = [x.strip() for x in str(item).split('|')] + ['', '', '', '']
        cards.append(p[:5])
    if len(cards) > 8:
        raise ValueError('projects는 8개까지입니다. 대표 프로젝트만 고르고 나머지는 부록으로 옮기세요.')
    flat = sum(1 for c in cards if c[2] and not re.search(r'\d', c[2]))
    checks = [f'숫자 없는 성과 {flat}개'] if flat and flat == len(cards) else []
    cols = 2 if len(cards) <= 2 else 3 if len(cards) in (3, 5, 6) else 4
    rows = math.ceil(len(cards) / cols)
    gap = 20
    cw, ch = (width - gap * (cols - 1)) / cols, (height - gap * (rows - 1)) / rows
    out = [f'<!-- portfolio projects: {len(cards)}{"; check: " + ", ".join(checks) if checks else ""} -->']
    tiles = 0
    for n, (name, meta, win, image, link) in enumerate(cards):
        x, y = left + (n % cols) * (cw + gap), top + (n // cols) * (ch + gap)
        ih = min(ch - 96, cw * ((0.75 if cols <= 3 else 0.95) if rows == 1 else 0.56))  # one row: taller pictures
        href = _href(link) if link else None
        hit = _number(win) if win else None
        if image:
            image = _fitted(image, cw / ih)
            out.append(_linked(f'<img data-pptx="image" src="{escape(image)}" alt="{escape(name)} 화면" style="position:absolute;'
                               f'left:{x:.0f}px;top:{y:.0f}px;width:{cw:.0f}px;height:{ih:.0f}px;object-fit:cover;border-radius:8px">', href))
            if hit:  # the result as a badge on the picture, where the eye lands first
                bw = _est(hit[0], 15) + 24
                out.append(_box(x + 12, y + 12, bw, 30, '#FFFFFF', 15).replace('data-pptx="shape"', 'data-pptx="shape" data-overlap', 1))
                out.append(_text(x + 12, y + 12, bw, 30, hit[0], 15, _solid(accent), True, 'center'))
        else:  # no picture: a number tile that says the result, not an empty frame
            tile = _mix(_solid(accent), INK, 0.18 * (tiles % 3))  # the first tile in the accent itself, later ones deeper
            tiles += 1
            out.append(_linked(_box(x, y, cw, ih, tile, 8), href))
            big, label = hit if hit else (f'{n + 1:02d}', name)
            label = label or name
            size = next((z for z in (64, 56, 48, 40, 32) if _est(big, z) <= cw - 48 and z * 1.3 <= ih * 0.6), 28)
            out.append(_text(x + 24, y + ih / 2 - size * 0.85, cw - 48, size * 1.35, big, size, _ink(tile), True))
            out.append(_text(x + 24, y + ih / 2 + size * 0.55, cw - 48, 22, label, 14, _ink(tile)))
        out.append(_text(x, y + ih + 10, 40, 22, f'{n + 1:02d}', 14, _readable(accent), True))
        out.append(_linked(_text(x + 36, y + ih + 10, cw - 36 - (24 if href else 0), 24, name, 17, FG, True), href))
        if href:  # a small arrow says the title opens something
            out.append(_linked(_icon(x + cw - 20, y + ih + 13, 18, 'arrow-up-right', accent), href))
        out.append(_wrap(x, y + ih + 38, cw, 20, meta, (13, 12), FG2))
        if win and (image or not hit):  # a number tile already says it
            out.append(_wrap(x, y + ih + 62, cw, max(ch - ih - 62, 20), win, (14, 13, 12), _mix(accent, FG, 0.25), True))
    return '\n'.join(out)


def _stats(items, left, top, width, height, accent):
    """Numbers that sum a person up: "40회|사용성 테스트|직접 설계·진행", 2-5 side by side, as large as the columns allow."""
    rows = [[p.strip() for p in str(i).split('|')] + ['', ''] for i in items]
    if not 2 <= len(rows) <= 5:
        raise ValueError('stats는 "값|무엇|맥락"을 2~5개 줍니다(예: "40회|사용성 테스트|직접 설계·진행").')
    flat = [r[0] for r in rows if not re.search(r'\d', r[0])]
    gap = 32 if width >= 800 else 20
    cw = (width - gap * (len(rows) - 1)) / len(rows)
    longest = max((r[0] for r in rows), key=lambda v: _est(v, 10))
    size = next((z for z in (96, 84, 72, 64, 56, 48, 40) if _est(longest, z) <= cw - 28 and z * 1.25 + 120 <= height), 36)
    lh = round(size * 1.25)
    out = [f'<!-- portfolio stats: {len(rows)}; free below from top {top + lh + 140:.0f}'
           f'{"; check: 숫자 없는 값 " + ", ".join(flat) if flat else ""} -->']
    for k, (value, what, ctx, *_) in enumerate(rows):
        x = left + k * (cw + gap)
        out.append(_box(x, top, 40, 4, accent, 2))
        out.append(f'<p data-pptx="text" style="position:absolute;margin:0;left:{x:.0f}px;top:{top + 16:.0f}px;width:{cw:.0f}px;'
                   f'height:{lh}px;font-size:{size}px;line-height:{lh}px;font-weight:700;letter-spacing:-2px;color:{accent}">'
                   f'{escape(value)}</p>')
        out.append(_wrap(x, top + 24 + lh, cw, 56, what, (20, 18, 17, 16), FG, True))
        if ctx:
            out.append(_wrap(x, top + 84 + lh, cw, 44, ctx, (15, 14, 13), FG2))
    return '\n'.join(out)


def _delta(a, b):
    """'41%' -> '59%': '+18%p'; '7단계' -> '3단계': '-57%'; None when the two do not share a unit."""
    if any(len(re.findall(r'[\d,]*\.?\d+', t)) != 1 for t in (a, b)):  # '2분 20초': more than one figure, no honest single change
        return None
    ma = re.search(r'([+-]?[\d,]*\.?\d+)\s*([^\d\s]*)', a)
    mb = re.search(r'([+-]?[\d,]*\.?\d+)\s*([^\d\s]*)', b)
    if not ma or not mb or ma.group(2) != mb.group(2):
        return None
    va, vb = float(ma.group(1).replace(',', '')), float(mb.group(1).replace(',', ''))
    if ma.group(2) == '%':
        d = vb - va
        return f'{d:+.1f}'.rstrip('0').rstrip('.') + '%p'
    if not va:
        return None
    return f'{(vb - va) / abs(va) * 100:+.0f}%'


def _compare(items, left, top, width, height, accent, frame='none'):
    """Before and after: "이전|제목|이미지|줄; 줄", "이후|…", then metrics "가입 완료율|41%|59%" whose change is
    computed, never typed. frame phone or browser puts screenshots in a device frame."""
    if len(items) < 2:
        raise ValueError('compare는 "이전|제목|이미지|줄; 줄"과 "이후|…" 두 줄을 주고, 지표 "이름|이전값|이후값"을 더합니다.')
    sides = [[p.strip() for p in str(i).split('|')] + ['', '', ''] for i in items[:2]]
    metrics = [[p.strip() for p in str(i).split('|')] + ['', ''] for i in items[2:5]]
    from .html_parts import browser, phone
    mh = 76 if metrics else 0
    gap = 96
    cw = (width - gap) / 2
    ah = height - mh - (20 if metrics else 0)
    out = [f'<!-- portfolio compare: {len(metrics)} metric{"s" if len(metrics) != 1 else ""}{"" if metrics else "; check: 변화를 보여 줄 지표 없음"} -->']
    for k, (label, title, image, body, *_) in enumerate(sides):
        x = left + k * (cw + gap)
        after = k == 1
        chip = _solid(accent) if after else _mix('#FFFFFF', INK, 0.12)
        lw = _est(label or ('이후' if after else '이전'), 14) + 28
        out.append(_box(x, top, lw, 30, chip, 15))
        out.append(_text(x, top, lw, 30, label or ('이후' if after else '이전'), 14, _ink(chip), True, 'center'))
        lines = [t.strip() for t in body.split(';') if t.strip()]
        y0 = top + 46
        if image and frame == 'phone':  # a tall screen beside its words
            ph = ah - 46
            pw = ph * 0.49
            out.append(phone(x, y0, ph, image, f'{label} 화면'))
            tx, tw_ = x + pw + 28, cw - pw - 28
            out.append(_wrap(tx, y0 + 8, tw_, 64, title, (24, 22, 20, 18), FG, True))
            out.append(_bullets(tx, y0 + 84, tw_, ph - 90, lines, FG if after else FG2, sizes=(18, 17, 16, 15, 14, 13)))
            continue
        if image:
            ih = (ah - 46) * 0.58
            if frame == 'browser':
                out.append(browser(x, y0, cw, ih, image, f'{label} 화면', 'example.com'))
            else:
                out.append(f'<img data-pptx="image" src="{escape(image)}" alt="{escape(label)} 화면" style="position:absolute;'
                           f'left:{x:.0f}px;top:{y0:.0f}px;width:{cw:.0f}px;height:{ih:.0f}px;object-fit:cover;border-radius:10px">')
            ty = y0 + ih + 16
        else:  # words only: a card, the after side tinted with the accent
            out.append(_box(x, y0, cw, ah - 46, _mix('#FFFFFF', accent, 0.08) if after else _mix('#FFFFFF', INK, 0.04), 12))
            x, ty, cw_in = x + 24, y0 + 22, cw - 48
        tw_ = cw - 48 if not image else cw
        ink, muted = (FG, FG2) if image else (INK, MUTED)
        out.append(_wrap(x, ty, tw_, 64, title, (24, 22, 20, 18), ink, True))
        out.append(_bullets(x, ty + 70, tw_, max(top + ah - ty - 82, 24), lines, ink if after else muted, sizes=(18, 17, 16, 15, 14, 13)))
    cx, cy = left + cw + gap / 2, top + 46 + (ah - 46) / 2
    out.append(_dot(cx, cy, 26, '#FFFFFF', f';border:1.5px solid {_mix("#FFFFFF", INK, 0.2)}'))
    out.append(_icon(cx - 13, cy - 13, 26, 'arrow-right', _solid(accent)))
    if metrics:
        my = top + height - mh
        out.append(_box(left, my - 10, width, 1, _mix(GROUND, FG, 0.22)))
        mw = width / len(metrics)
        for k, (name, a, b, *_) in enumerate(metrics):
            x = left + k * mw
            d = _delta(a, b)
            out.append(_text(x, my + 4, mw - 16, 20, name, 14, FG2, True))
            vs = next((z for z in (28, 26, 24, 21, 18) if _est(f'{a} → {b}', z) * 1.1 + (_est(' ' + d, 16) if d else 0) <= mw - 32), 16)
            out.append(f'<p data-pptx="text" style="position:absolute;margin:0;left:{x:.0f}px;top:{my + 28:.0f}px;width:{mw - 16:.0f}px;'
                       f'height:48px;font-size:{vs}px;line-height:44px;font-weight:700;color:{FG}">{escape(a)} → '
                       f'<span style="color:{_readable(accent, 3.2 if vs >= 24 else 4.6)}">{escape(b)}</span>'
                       + (f' <span style="font-size:16px;color:{FG2}">{escape(d)}</span>' if d else '') + '</p>')
    return '\n'.join(out)


def _quote(items, left, top, width, height, accent):
    """What a colleague said: "인용문|이름|관계·함께 한 일", 1-3 side by side. Only words actually received, with leave."""
    rows = [[p.strip() for p in str(i).split('|')] + ['', ''] for i in items]
    if len(rows) > 3:
        raise ValueError('quote는 3개까지입니다. 가장 구체적인 말만 고르세요.')
    nameless = sum(1 for r in rows if not r[1])
    out = [f'<!-- portfolio quote: {len(rows)}; 실제로 받은 말을 당사자 허락을 받고 씁니다'
           f'{"; check: 출처 없는 추천사 " + str(nameless) + "개" if nameless else ""} -->']
    gap = 48
    cw = (width - gap * (len(rows) - 1)) / len(rows)
    sizes = {1: (48, 44, 40, 36, 34, 32, 30, 28), 2: (36, 34, 32, 30, 28, 26, 24, 22, 20), 3: (26, 24, 22, 20, 18, 17, 16)}[len(rows)]
    for k, (said, name, role, *_) in enumerate(rows):
        x = left + k * (cw + gap)
        out.append(_icon(x, top, 44 if len(rows) == 1 else 36, 'quote', _readable(accent, 3.2), 2.5))
        qh = height - 150
        out.append(_wrap(x, top + 64, cw, qh, said, sizes, FG, True))
        fy = top + height - 64
        out.append(_box(x, fy - 18, 48, 2, accent))
        out.append(_dot(x + 22, fy + 22, 22, _mix('#FFFFFF', accent, 0.18)))
        out.append(_text(x, fy, 44, 44, (name or '?')[:1], 17, _card(_mix(accent, INK, 0.45)), True, 'center'))
        out.append(_text(x + 58, fy, cw - 58, 24, name or '이름', 16, FG, True))
        if role:
            out.append(_text(x + 58, fy + 24, cw - 58, 20, role, 13, FG2))
    return '\n'.join(out)
