"""`pptkit html portfolio <kind>`: the pages a job or freelance portfolio is made of, as editable fragments.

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

from .html_diagrams import _icon
from .html_frameworks import (INK, MUTED, _amount, _box, _bullets, _dot, _ink, _mix, _parse, _text, _wrap)

KINDS = ('profile', 'career', 'skills', 'case', 'projects')
LEVEL = {'상': 5, '중': 3, '하': 2, '상급': 5, '중급': 3, '초급': 2, 'high': 5, 'mid': 3, 'low': 2}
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


def _readable(color, need=4.6):
    """The accent darkened toward ink just enough for small text on white or the editorial paper (#F2F0E9)."""
    from .html_frameworks import _contrast
    for t in (0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6):
        c = _mix(color, INK, t)
        if _contrast(c, '#F2F0E9') >= need:
            return c
    return INK


def _est(text, size):
    """Width of one line of text, the way Pretendard sets Korean and Latin."""
    return sum(size * (0.58 if ord(c) < 128 else 0.98) for c in str(text))


def _months(period):
    """'2023.03–현재' -> (start, end, months); dates as year.month, '현재' or '재직' for now."""
    parts = re.split(r'\s*[–~\-—]\s*', str(period).strip(), maxsplit=1)
    def when(text):
        if not text or re.search(r'현재|재직|진행|now|present', text, re.I):
            t = date.today()
            return t.year, t.month
        m = re.match(r'(\d{4})(?:[.\-/년\s]*(\d{1,2}))?', text.strip())
        return (int(m.group(1)), int(m.group(2) or 1)) if m else None
    a = when(parts[0])
    b = when(parts[1]) if len(parts) > 1 else a
    if not a or not b:
        return None
    return a, b, (b[0] - a[0]) * 12 + b[1] - a[1] + 1


def _span(months):
    y, m = divmod(max(months, 0), 12)
    return (f'{y}년 ' if y else '') + (f'{m}개월' if m else '') or '1개월'


GUIDE = {
    'profile': ('인적사항·연락처·강점·도구 한 장', ['김하늘|프로덕트 디자이너|데이터로 사용 흐름을 고치는 디자이너',
                '연락처|haneul@example.com; github.com/haneul', '강점|사용성 테스트 40회; 디자인 시스템 운영', '도구|Figma; SQL; Notion']),
    'career': ('경력 연표(최근 순, 총 경력·재직 기간 자동 계산, 공백·겹침 확인)',
               ['2023.03–현재|핀테크 A사|프로덕트 디자이너|가입 전환율 +18%', '2021.01–2023.02|커머스 B사|UX 디자이너|장바구니 이탈 -12%p']),
    'skills': ('숙련도와 근거(1-5, %, 상·중·하)', ['디자인|Figma|5|디자인 시스템 2개 구축', '데이터|SQL|3|대시보드 쿼리 작성']),
    'case': ('프로젝트 사례 한 장: 메타(기간·역할·팀·기여도·도구·링크) → 문제·접근·결과·배운 점',
             ['가입 흐름 개편|7단계 가입을 3단계로', '기간|2023.04–09', '역할|리드 디자이너', '팀|4명', '기여도|60%',
              '문제|가입 완료율 41%', '접근|퍼널 분석; 테스트 12회', '결과|가입 완료율 +18%p; 문의 -320건']),
    'projects': ('프로젝트 목록 카드(이미지·링크)', ['가입 흐름 개편|2023 · 리드|완료율 +18%p|shots/signup.png|example.com/signup',
                                            '디자인 시스템|2022 · 공동 리드|컴포넌트 120개']),
}


def guide():
    lines = ['포트폴리오 부품(pptkit html portfolio <종류> "항목" ...). 작성 기준: references/portfolio.md']
    for kind, (what, example) in GUIDE.items():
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


def portfolio(kind, items, left=64, top=170, width=1152, height=480, accent='#1F3A68'):
    if kind not in KINDS:
        raise ValueError(f'portfolio 종류는 {", ".join(KINDS)} 중 하나입니다.')
    if not items:
        raise ValueError('항목을 하나 이상 주세요.')
    from .html_frameworks import _contrast
    if _contrast(accent, '#F2F0E9') < 3:  # a light accent made for dark slides: darkened so marks and numbers read on paper
        accent = _readable(accent, 3.2)
    return {'profile': _profile, 'career': _career, 'skills': _skills, 'case': _case, 'projects': _projects}[kind](
        items, left, top, width, height, accent)


def _profile(items, left, top, width, height, accent):
    head = [p.strip() for p in str(items[0]).split('|')] + ['', '']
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
    out.append(_text(left + 16, y + 38, lw - 32, 22, head[1], 15, _mix(accent, INK, 0.3), True, 'center'))
    y += 72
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
                             _mix(accent, INK, 0.2)))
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
        cols = 2 if len(blocks) > 1 and gw >= 380 else 1
        rows = math.ceil(len(blocks) / cols)
        area = height - (th + gap if tools else 0)
        bw, bh = (gw - gap * (cols - 1)) / cols, (area - gap * (rows - 1)) / rows
        for n, (name, lines) in enumerate(blocks):
            x, y0 = gx + (n % cols) * (bw + gap), top + (n // cols) * (bh + gap)
            w = gw if cols == 2 and n == len(blocks) - 1 and n % 2 == 0 else bw  # an odd last block takes the row
            out.append(_block(x, y0, w, bh, name, lines, accent, card, icon=icons.get(name, 'circle-dot')))
    if tools:
        y0 = top + height - th
        out.append(_box(gx, y0, gw, th, card, 10))
        out.append(_icon(gx + 16, y0 + 17, 26, 'wrench', accent))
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
            issues.append(f'{b["org"]}→{a["org"]} 사이 {gap}개월 공백')
        elif gap < -1:
            issues.append(f'{b["org"]}·{a["org"]} {-gap}개월 겹침')
    out = [f'<!-- portfolio career: {len(rows)} role{"s" if len(rows) != 1 else ""}, {_span(total)}{"; check: " + ", ".join(issues) if issues else ""} -->',
           _text(left, top, 160, 24, f'총 경력 {_span(total)}', 15, _mix(accent, INK, 0.25), True)]
    bx, bw = left + 168, width - 168  # tenure at a glance: one bar, oldest to newest, each role as long as it lasted
    x = bx
    for k, r in enumerate(reversed(rows)):
        sw = bw * r['span'][2] / max(total, 1) - (3 if k < len(rows) - 1 else 0)
        newest = k == len(rows) - 1
        out.append(_box(x, top + 8, max(sw, 2), 10, accent if newest else _mix('#FFFFFF', accent, 0.25 + 0.35 * k / max(len(rows) - 1, 1)), 3))
        if sw >= _est(r['org'], 12) + 6:
            out.append(_text(x, top + 22, sw, 18, r['org'], 12, INK if newest else MUTED, newest))
        x += sw + 3
    lx = left + 168
    body = top + 64
    need = [44 + 22 * len(r['wins']) for r in rows]
    avail = height - 64 - (28 if issues else 0)
    unit = min(1.6, avail / max(sum(need), 1))  # a short career spreads out a little, a long one packs tighter
    ends = []
    y = body
    for k, r in enumerate(rows):
        h = need[k] * unit
        ends.append(y + 11)
        out.append(_text(left, y, 150, 22, r['period'], 13, MUTED, True, 'right'))
        out.append(_text(left, y + 20, 150, 18, _span(r['span'][2]), 12, MUTED, False, 'right'))
        ow = min(_est(r['org'], 18) + 10, (width - 192) * 0.6)
        out.append(_text(lx + 24, y, ow, 24, r['org'], 18, INK, True))
        out.append(_text(lx + 24 + ow + 12, y + 2, width - 192 - ow - 12, 22, r['role'], 14, _mix(accent, INK, 0.3), True))
        if r['wins']:
            out.append(_bullets(lx + 24, y + 30, width - 192, max(h - 34, 20), r['wins'], MUTED, sizes=(14, 13, 12)))
        y += h
    out.insert(2, _box(lx - 1, ends[0], 2, max(ends[-1] - ends[0], 1), _mix('#FFFFFF', accent, 0.35)))  # first dot to last
    for k, e in enumerate(ends):  # the current role filled, the past ones hollow
        out.append(_dot(lx, e, 8 if k else 10, accent if k == 0 else '#FFFFFF', f';border:2.5px solid {accent}'))
    if issues:
        out.append(_text(left, top + height - 20, width, 20, '⚠ ' + ' · '.join(issues) + ': 이유(학업·창업·휴식)를 한 줄 적어 두면 질문이 줄어듭니다',
                         12, '#8A5300', True))
    return '\n'.join(out)


def _skills(items, left, top, width, height, accent):
    rows = []
    for item in items:
        p = [x.strip() for x in str(item).split('|')] + ['', '', '']
        raw = p[2].rstrip('%')
        if p[2] in LEVEL:
            level = LEVEL[p[2]]
        else:
            try:
                v = float(raw)
            except ValueError:
                raise ValueError(f'skills 항목은 "분류|스킬|수준(1-5, %, 상·중·하)[|근거]"입니다: {item}')
            level = max(1, min(5, round(v / 20) if v > 5 else round(v)))
        rows.append((p[0] or '역량', p[1], level, p[3]))
    groups = {}
    for g, *rest in rows:
        groups.setdefault(g, []).append(rest)
    tops = sum(1 for _, _, lv, _ in rows if lv == 5)
    bare = [s for _, s, _, why in rows if not why]
    checks = ([f'최고 수준이 {tops}개 중 {tops}개'] if tops == len(rows) and len(rows) >= 3 else []) + \
             ([f'근거 없는 수준 {len(bare)}개'] if bare and len(bare) == len(rows) else [])
    out = [f'<!-- portfolio skills: {len(rows)} in {len(groups)} groups{"; check: " + ", ".join(checks) if checks else ""} -->']
    gap = 24
    cols = min(3, len(groups), max(1, int((width + gap) // 320)))
    cw = (width - gap * (cols - 1)) / cols
    legend = ' · '.join(f'{k} {v}' for k, v in sorted(LEVEL_WORDS.items(), reverse=True) if k >= 2)
    out.append(_text(left, top + height - 20, width, 20, f'수준 {legend}', 12, MUTED))
    col_rows = math.ceil(len(groups) / cols)
    gh = (height - 30 - gap * (col_rows - 1)) / col_rows
    for n, (group, skills) in enumerate(groups.items()):
        x, y = left + (n % cols) * (cw + gap), top + (n // cols) * (gh + gap)
        out.append(_box(x, y, cw, 2, accent))
        out.append(_text(x, y + 8, cw, 26, group, 16, _mix(accent, INK, 0.3), True))
        rh = min(88, (gh - 42) / max(len(skills), 1))
        big = rh >= 70  # few skills in a tall column: larger rows instead of empty paper below
        ns, ws, r, step = (17, 14, 7, 21) if big else (15, 12, 6, 18)
        for k, (name, level, why) in enumerate(skills):
            ry = y + 42 + k * rh
            slug = _logo(name)
            tx = x
            if slug:
                from .html_parts import brand_set, brand_svg
                b = brand_set()[slug]
                out.append(f'<i data-pptx="brand" data-brand="{slug}" data-color="#{b["hex"]}" title="{escape(b["title"])}" '
                           f'style="position:absolute;left:{x:.0f}px;top:{ry + 2:.0f}px;width:{ns + 3}px;height:{ns + 3}px;display:block">'
                           f'{brand_svg(slug)}</i>')
                tx = x + ns + 11
            out.append(_text(tx, ry, cw - (tx - x) - 5 * step - 6, ns + 8, name, ns, INK, True))
            for d in range(5):  # five dots: the level, read at a glance
                out.append(_dot(x + cw - 5 * step + r + d * step, ry + (ns + 8) / 2, r, accent if d < level else '#DDE2E7'))
            if why and rh >= 40:
                out.append(_text(tx, ry + ns + 9, cw - (tx - x), ws + 6, why, ws, MUTED))
    if checks:
        out.append(_text(left, top + height - 42, width, 20, '⚠ ' + ' · '.join(checks) + ': 근거(기간·실무 횟수·결과물)를 적고 수준을 나누면 믿음이 갑니다',
                         12, '#8A5300', True))
    return '\n'.join(out)


def _number(line):
    """'전환율 +18%' -> ('+18%', '전환율'); the first figure with its sign and unit becomes the big number."""
    m = re.search(r'([+\-−▲▼]?\s*[\d,.]+\s*(?:%p|%|배|만|억|천|명|건|개|일|시간|분|원|x|X)?)', line)
    if not m or not re.search(r'\d', m.group(1)):
        return None
    big = m.group(1).replace(' ', '')
    rest = (line[:m.start()] + line[m.end():]).strip(' ·:,-')
    return big, rest or line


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
           _text(left, top, width * 0.7, 34, head[0], 26, INK, True).replace('data-pptx="text"', 'data-pptx="text" data-title', 1)]
    if head[1]:
        out.append(_text(left, top + 36, width * 0.8, 24, head[1], 16, MUTED))
    body = top + 74
    mw = width * 0.28
    out.append(_box(left, body, mw, height - 74, _mix('#FFFFFF', accent, 0.07), 10))
    y = body + 16
    for name, value in meta:
        if name == '도구':
            out.append(_text(left + 16, y, mw - 32, 16, name, 12, MUTED, True))
            chips, h = _tools([v.strip() for v in value.split(';') if v.strip()], left + 16, y + 20, mw - 32, accent, 22)
            out += chips
            y += 30 + h
            continue
        out.append(_text(left + 16, y, mw - 32, 16, name, 12, MUTED, True))
        if name == '기여도':
            share = _amount(value)
            share = share if share is None or share <= 1 else share / 100
            out.append(_text(left + 16, y + 18, mw - 32, 22, value, 15, INK, True))
            if share is not None:
                out.append(_box(left + 16, y + 44, mw - 32, 6, '#FFFFFF', 3))
                out.append(_box(left + 16, y + 44, max(6, (mw - 32) * min(1, share)), 6, accent, 3))
            y += 62
            continue
        out.append(_linked(_wrap(left + 16, y + 18, mw - 32, 44, value, (15, 14, 13), INK, True), _href(value) if name == '링크' else None))
        y += 54 if _est(value, 15) < mw - 36 else 72
    sx = left + mw + 28
    sw = width - mw - 28
    parts = [(k, en, story[k]) for k, en in STORY if k in story] + [(k, '', v) for k, v in story.items() if k not in dict(STORY)]
    weights = [(2.2 if height >= 440 else 1.7) if k == '결과' and any(numbers) else 1 + 0.25 * len(v) for k, _, v in parts]
    avail = height - 74 - 12 * (len(parts) - 1)
    y = body
    for n, ((name, en, lines), wgt) in enumerate(zip(parts, weights)):
        h = avail * wgt / sum(weights)
        out.append(_box(sx, y, 4, h, accent if name == '결과' else _mix('#FFFFFF', accent, 0.4), 2))
        out.append(_text(sx + 16, y, 160, 22, f'{n + 1:02d} {name}', 15, _mix(accent, INK, 0.3), True))
        if en:
            out.append(_text(sx + sw - 160, y, 160, 22, en, 11, MUTED, False, 'right'))
        if name == '결과' and any(numbers):
            tiles = [t for t in numbers if t][:3]
            tw = (sw - 16 - 12 * (len(tiles) - 1)) / len(tiles)
            for k, (big, label) in enumerate(tiles):
                tx = sx + 16 + k * (tw + 12)
                out.append(_text(tx, y + 28, tw, 46, big, 36 if h >= 110 else 28, accent, True))
                out.append(_wrap(tx, y + 78, tw, max(h - 84, 18), label, (14, 13, 12), INK))
            rest = [r for r, t in zip(results, numbers) if not t] + [r for r, t in zip(results, numbers) if t][3:]
            if rest and h > 150:
                out.append(_bullets(sx + 16, y + h - 44, sw - 16, 40, rest, MUTED, sizes=(13, 12)))
        else:
            out.append(_bullets(sx + 16, y + 28, sw - 16, h - 32, lines, INK, sizes=(16, 15, 14, 13, 12)))
        y += h + 12
    if checks:
        out.append(_text(sx, top + 40, sw, 18, '⚠ ' + ' · '.join(checks), 12, '#8A5300', True, 'right'))
    return '\n'.join(out)


def _projects(items, left, top, width, height, accent):
    cards = []
    for item in items:
        p = [x.strip() for x in str(item).split('|')] + ['', '', '', '']
        cards.append(p[:5])
    if len(cards) > 8:
        raise ValueError('projects는 8개까지입니다. 대표 프로젝트만 고르고 나머지는 부록으로 옮기세요.')
    bare = sum(1 for c in cards if not c[3])
    flat = sum(1 for c in cards if c[2] and not re.search(r'\d', c[2]))
    checks = ([f'화면 자리 {bare}개(사진을 넣거나 자리를 지우세요)'] if bare else []) + \
             ([f'숫자 없는 성과 {flat}개'] if flat and flat == len(cards) else [])
    cols = 2 if len(cards) <= 2 else 3 if len(cards) in (3, 5, 6) else 4
    rows = math.ceil(len(cards) / cols)
    gap = 20
    cw, ch = (width - gap * (cols - 1)) / cols, (height - gap * (rows - 1)) / rows
    out = [f'<!-- portfolio projects: {len(cards)}{"; check: " + ", ".join(checks) if checks else ""} -->']
    for n, (name, meta, win, image, link) in enumerate(cards):
        x, y = left + (n % cols) * (cw + gap), top + (n // cols) * (ch + gap)
        ih = min(ch - 96, cw * (0.75 if rows == 1 else 0.56))  # one row: taller pictures, less empty paper below
        href = _href(link) if link else None
        if image:
            out.append(_linked(f'<img data-pptx="image" src="{escape(image)}" alt="{escape(name)} 화면" style="position:absolute;'
                               f'left:{x:.0f}px;top:{y:.0f}px;width:{cw:.0f}px;height:{ih:.0f}px;object-fit:cover;border-radius:8px">', href))
        else:
            out.append(_box(x, y, cw, ih, _mix('#FFFFFF', accent, 0.1), 8))
            out.append(_text(x, y, cw, ih, '화면·사진 자리', 13, _mix(accent, INK, 0.35), False, 'center'))
        out.append(_text(x, y + ih + 10, 40, 22, f'{n + 1:02d}', 14, _readable(accent), True))
        out.append(_linked(_text(x + 36, y + ih + 10, cw - 36 - (24 if href else 0), 24, name, 17, INK, True), href))
        if href:  # a small arrow says the title opens something
            out.append(_linked(_icon(x + cw - 20, y + ih + 13, 18, 'arrow-up-right', accent), href))
        out.append(_text(x, y + ih + 38, cw, 20, meta, 13, MUTED))
        if win:
            out.append(_text(x, y + ih + 62, cw, 22, win, 14, _mix(accent, INK, 0.25), True))
    return '\n'.join(out)
