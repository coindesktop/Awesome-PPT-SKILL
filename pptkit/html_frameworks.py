"""Planning frameworks as editable slides: SWOT, 3C, 4P, PEST(LE), five forces, business model canvas, lean canvas,
customer journey map, OKR, and more (trees, risk, RACI, BCG, decision matrix, balanced scorecard, roadmap, pricing...).

`pptkit html framework swot "브랜드 인지도; 전국 매장망" "온라인 약함" ...` prints shapes and text boxes placed to the
pixel. Each argument is one block: "내용; 내용" or "제목|내용; 내용" to rename the block. The text size is the largest
that fits each block (15 to 12 px); a block that still overflows stops the preview, so long notes get cut down.
"""
import math
import re
from html import escape

from .html_diagrams import _box, _icon, _ink, _mix, _scale, progress
from .html_diagrams import _text as _plain_text


def _text(x, y, w, h, text, size, color='#1B2430', bold=False, align='left', extra=''):
    """A one-line label; in a slot too narrow for "한글 · English" (or "한글 English") the English half goes, so
    a framework drawn in a small panel keeps its Korean names whole instead of overflowing."""
    text = str(text)
    est = lambda t: sum(size * (0.58 if ord(c) < 128 else 0.98) for c in t)
    m = re.match(r'^(.*[가-힣)].*?)\s*(?:·|\s)\s*([A-Za-z][A-Za-z .&/\-]*)$', text)
    if m and est(text) > w - 4:
        text = m.group(1).rstrip(' ·')
    return _plain_text(x, y, w, h, text, size, color, bold, align, extra)

INK, MUTED = '#1B2430', '#4E5968'
BLOCKS = {
    'swot': [('S', '강점', 'Strengths', '#1E8E5A'), ('W', '약점', 'Weaknesses', '#C77A12'),
             ('O', '기회', 'Opportunities', '#2F6F9F'), ('T', '위협', 'Threats', '#C0392B')],
    '3c': [('users', '고객', 'Customer', None), ('building-2', '자사', 'Company', None), ('swords', '경쟁사', 'Competitor', None)],
    '4p': [('package', '제품', 'Product', None), ('tag', '가격', 'Price', None), ('store', '유통', 'Place', None),
           ('megaphone', '판촉', 'Promotion', None), ('users-round', '사람', 'People', None), ('workflow', '프로세스', 'Process', None),
           ('building', '물리적 증거', 'Physical evidence', None)],
    'pest': [('landmark', '정치', 'Political', None), ('trending-up', '경제', 'Economic', None), ('users', '사회', 'Social', None),
             ('cpu', '기술', 'Technological', None), ('scale', '법·제도', 'Legal', None), ('leaf', '환경', 'Environmental', None)],
    '5forces': [(None, '산업 내 경쟁', 'Rivalry', None), (None, '신규 진입자의 위협', 'New entrants', None),
                (None, '대체재의 위협', 'Substitutes', None), (None, '공급자의 교섭력', 'Suppliers', None),
                (None, '구매자의 교섭력', 'Buyers', None)],
    'bmc': [(None, '핵심 파트너', 'Key Partners', None), (None, '핵심 활동', 'Key Activities', None),
            (None, '핵심 자원', 'Key Resources', None), (None, '가치 제안', 'Value Propositions', None),
            (None, '고객 관계', 'Customer Relationships', None), (None, '채널', 'Channels', None),
            (None, '고객 세그먼트', 'Customer Segments', None), (None, '비용 구조', 'Cost Structure', None),
            (None, '수익원', 'Revenue Streams', None)],
    'lean': [(None, '문제', 'Problem', None), (None, '해결책', 'Solution', None), (None, '핵심 지표', 'Key Metrics', None),
             (None, '고유 가치 제안', 'Unique Value Proposition', None), (None, '경쟁 우위', 'Unfair Advantage', None),
             (None, '채널', 'Channels', None), (None, '고객군', 'Customer Segments', None), (None, '비용 구조', 'Cost Structure', None),
             (None, '수익원', 'Revenue Streams', None)],
}
# canvas grids: block -> (column, row, column span, row span) on 10 columns x 4 rows (bottom row: costs, revenue)
CANVAS = [(0, 0, 2, 2.7), (2, 0, 2, 1.35), (2, 1.35, 2, 1.35), (4, 0, 2, 2.7), (6, 0, 2, 1.35), (6, 1.35, 2, 1.35),
          (8, 0, 2, 2.7), (0, 2.7, 5, 1.3), (5, 2.7, 5, 1.3)]  # the cost and revenue row gets room for three lines
LEAN = CANVAS


def _step(n):
    """A click-step marker; framework() turns it into data-anim/data-step with --reveal and drops it otherwise."""
    return f'<!--step:{int(n)}-->'


def _reveal(frag, on):
    """Everything after a step marker joins that click: the same number, the same click, wherever it sits."""
    parts = re.split(r'<!--step:(\d+)-->', frag)
    if not on:
        return ''.join(parts[0::2])
    out = [parts[0]]
    for step, chunk in zip(parts[1::2], parts[2::2]):
        out.append(re.sub(r'<(div|p|i|table)\b(?=[^>]*data-pptx=)', rf'<\1 data-anim="fade" data-step="{step}"', chunk))
    return ''.join(out)


def _parse(item):
    """'제목|가; 나' -> ('제목', ['가', '나']); '가; 나' -> (None, [...])."""
    title, _, body = str(item).rpartition('|') if '|' in str(item) else ('', '', str(item))
    lines = [t.strip() for t in body.replace('\n', ';').split(';') if t.strip()]
    return (title.strip() or None), lines


MARKS = {  # a line that starts with one of these gets a coloured tag instead of the bullet (dark enough on tints)
    '[상]': ('상', '#B3261E'), '[중]': ('중', '#8A5300'), '[하]': ('하', '#245B87'), '[높음]': ('높음', '#B3261E'),
    '[보통]': ('보통', '#8A5300'), '[낮음]': ('낮음', '#245B87'), '[+]': ('▲', '#17734A'), '[-]': ('▼', '#B3261E'),
    '[!]': ('!', '#B3261E'),
}


def _mark(line):
    for key, (label, color) in MARKS.items():
        if line.startswith(key):
            return label, color, line[len(key):].strip()
    return None, None, line


def _line(t, tag=None):
    strong = t.endswith('*') and not t.endswith('\\*')  # "핵심 원인*": the line that matters most, in bold
    t = t[:-1].rstrip() if strong else t
    label, color, rest = _mark(t)
    body = escape(rest if label else t)
    body = f'<b>{body}</b>' if strong else body
    if label:
        return f'<span style="color:{color};font-weight:700">{escape(label)}</span> {body}'
    if tag:  # a numbered line (P1, G2) that other blocks refer to
        return f'<span style="color:{tag[1]};font-weight:700">{escape(tag[0])}</span> {body}'
    return ('▶ ' if strong else '• ') + body


def _bullets(x, y, w, h, lines, color=INK, sizes=(15, 14, 13, 12), tags=None):
    """Bulleted lines in the largest size whose wrapped height fits (h), estimated the way Pretendard sets Korean.
    Lines starting with [상]/[중]/[하], [+]/[-] or [!] get a coloured tag (impact, opportunity/threat, warning)."""
    if not lines:
        return ''
    for size in sizes:
        lh = round(size * 1.45)
        per = max(4, int((w - 4) / (size * 0.93)))
        rows = sum(math.ceil((len(t) + 2) / per) for t in lines)
        if rows * lh <= h:
            break
    body = '<br>'.join(_line(t, tags[i] if tags and i < len(tags) else None) for i, t in enumerate(lines))
    return (f'<p data-pptx="text" style="position:absolute;margin:0;left:{x:.0f}px;top:{y:.0f}px;width:{w:.0f}px;'
            f'height:{h:.0f}px;font-size:{size}px;line-height:{lh}px;color:{color};text-align:left">{body}</p>')


def _focus(title):
    """("가치 제안*") -> ("가치 제안", True): a block the slide is about gets an accent border."""
    return (title[:-1].rstrip(), True) if title and title.endswith('*') else (title, False)


def _block(x, y, w, h, title, lines, accent, fill, eng=None, icon=None, letter=None, head=None, inset=0):
    """A card: tinted body, a title row (letter badge or icon), bullets below. inset pushes the title right (room for
    something drawn over the card's corner)."""
    title, hot = _focus(title)
    out = [_box(x, y, w, h, fill, 10, f';border:2.5px solid {head or accent}' if hot else '')]
    tx = x + 16 + inset
    if letter:
        out.append(_box(x + 14, y + 14, 34, 34, head or accent, 8))
        out.append(_text(x + 14, y + 14, 34, 34, letter, 20, _ink(head or accent), True, 'center'))
        tx = x + 58
    elif icon:
        out.append(_icon(x + 16, y + 17, 26, icon, head or accent))
        tx = x + 52
    out.append(_text(tx, y + 14, w - (tx - x) - 12, 34, title, 17, _mix(head, INK, 0.45) if head else INK, True))  # darker: readable on the tint
    if eng:
        out.append(_text(x + w - 140, y + 18, 124, 26, eng, 11, MUTED, False, 'right'))
    out.append(_bullets(x + 16, y + 60, w - 32, h - 72, lines, sizes=(20, 18, 17, 16, 15, 14, 13, 12)))
    return '\n'.join(out)


FOUR_C = ['고객 가치', '고객 비용', '편의성', '소통']  # Customer value, Cost, Convenience, Communication


def _cards(kind, items, left, top, width, height, accent, cols, fourc=False):
    spec = BLOCKS[kind][:len(items)] if kind in ('pest', '4p') else BLOCKS[kind]
    if kind == 'pest' and len(items) not in (4, 6):
        raise ValueError('pest는 4개(PEST)나 6개(PESTLE) 항목입니다.')
    if kind == '4p' and len(items) not in (4, 7):
        raise ValueError('4p는 4개(4P)나 서비스업용 7개(7P: 사람·프로세스·물리적 증거 추가) 항목입니다.')
    if len(items) != len(spec):
        raise ValueError(f'{kind}는 항목 {len(spec)}개가 필요합니다: ' + ', '.join(s[1] for s in spec))
    rows = math.ceil(len(spec) / cols)
    gap = 16
    w, h = (width - gap * (cols - 1)) / cols, (height - gap * (rows - 1)) / rows
    # short notes: cards only as tall as the longest one needs at 18 px, so the space below stays free for a takeaway
    per = max(4, int((w - 36) / (18 * 0.93)))
    need = max(72 + sum(math.ceil((len(t) + 2) / per) for t in _parse(item)[1]) * 26 + 16 for item in items)
    h = min(h, max(need, 150))
    used = rows * h + gap * (rows - 1)
    out = [f'<!-- framework {kind}: {used:.0f}px of {height:.0f}px used; free below from top {top + used + 24:.0f} -->']
    for i, ((mark, ko, en, color), item) in enumerate(zip(spec, items)):
        out.append(_step(i + 1))
        title, lines = _parse(item)
        x, y = left + (i % cols) * (w + gap), top + (i // cols) * (h + gap)
        head = color or accent
        out.append(_block(x, y, w, h, title or ko, lines, accent, _mix('#FFFFFF', head, 0.08),
                          (f'→ {FOUR_C[i]}' if fourc and kind == '4p' and i < 4 else en),
                          icon=mark if not color else None, letter=mark if color else None, head=head if color else None))
    if fourc and kind == '4p':
        out.append(f'<!-- 4P x 4C: each card names the customer view at the top right ({", ".join(FOUR_C)}) -->')
    return '\n'.join(out)


def _swot(items, left, top, width, height, accent):
    """The classic SWOT: helpful/harmful across the top, internal/external down the side."""
    side, head = 64, 30
    out = [_cards('swot', items, left + side, top + head, width - side, height - head, accent, 2)]
    used = int(out[0].split('px of', 1)[0].rsplit(' ', 1)[1])  # the cards say how tall they came out
    half = (width - side - 16) / 2
    row = (used - 16) / 2
    for i, label in enumerate(('도움이 되는 요인', '해가 되는 요인')):
        out.append(_text(left + side + i * (half + 16), top, half, 24, label, 13, MUTED, True, 'center'))
    for i, label in enumerate(('내부', '외부')):
        out.append(_box(left, top + head + i * (row + 16), side - 12, row, '#EEF1F4', 8))
        out.append(_text(left, top + head + i * (row + 16), side - 12, row, label, 15, INK, True, 'center'))
    return '\n'.join(out)


def _tows(items, left, top, width, height, accent):
    """TOWS: strategies from SWOT. 4 items: SO, WO, ST, WT; 8 items: S, W, O, T first, then the four strategies."""
    if len(items) not in (4, 8):
        raise ValueError('tows는 전략 4개(SO, WO, ST, WT) 또는 요인 4개(S, W, O, T)와 전략 4개입니다.')
    factors = [_parse(i)[1] for i in items[:4]] if len(items) == 8 else [[], [], [], []]
    factors = [[f'{"SWOT"[k]}{n}. {t}' for n, t in enumerate(lines, 1)] for k, lines in enumerate(factors)]  # S1, O2 ...
    plans = items[-4:]
    side, head, gap = width * 0.22, (150 if len(items) == 8 else 64), 10
    cw, rh = (width - side - gap * 2) / 2, (height - head - gap * 2) / 2
    swot = BLOCKS['swot']
    out = ['<!-- framework tows -->', _box(left, top, side, head, '#EEF1F4', 8),
           _text(left + 12, top, side - 24, head, '내부 ↔ 외부', 14, MUTED, True, 'center')]
    for i, k in enumerate((0, 1)):  # S, W across the top
        x = left + side + gap + i * (cw + gap)
        mark, ko, en, color = swot[k]
        out.append(_box(x, top, cw, head, _mix('#FFFFFF', color, 0.1), 8))
        out.append(_text(x + 12, top + 6, cw - 24, 26, f'{mark} · {ko}', 16, _mix(color, INK, 0.45), True))
        out.append(_bullets(x + 12, top + 36, cw - 24, head - 42, factors[k], sizes=(14, 13, 12, 11)))
    for j, k in enumerate((2, 3)):  # O, T down the side
        y = top + head + gap + j * (rh + gap)
        mark, ko, en, color = swot[k]
        out.append(_box(left, y, side, rh, _mix('#FFFFFF', color, 0.1), 8))
        out.append(_text(left + 12, y + 8, side - 24, 26, f'{mark} · {ko}', 16, _mix(color, INK, 0.45), True))
        out.append(_bullets(left + 12, y + 40, side - 24, rh - 48, factors[k], sizes=(14, 13, 12, 11)))
    names = [('SO 전략', '강점으로 기회를 잡는다'), ('WO 전략', '약점을 보완해 기회를 잡는다'),
             ('ST 전략', '강점으로 위협을 피한다'), ('WT 전략', '약점과 위협을 함께 줄인다')]
    for n, item in enumerate(plans):
        out.append(_step(n + 1))
        title, lines = _parse(item)
        x, y = left + side + gap + (n % 2) * (cw + gap), top + head + gap + (n // 2) * (rh + gap)
        fill = _mix('#FFFFFF', accent, 0.16) if n == 0 else '#F3F5F7'
        out.append(_box(x, y, cw, rh, fill, 8))
        out.append(_text(x + 14, y + 8, cw - 28, 26, title or names[n][0], 16, accent if n == 0 else INK, True))
        out.append(_text(x + 14, y + 32, cw - 28, 20, names[n][1], 11, MUTED))
        out.append(_bullets(x + 14, y + 58, cw - 28, rh - 66, lines, sizes=(17, 16, 15, 14, 13, 12)))
    return '\n'.join(out)


def _venn(items, left, top, width, height, accent):
    """3C as three overlapping circles with the key success factor where they meet (4th item)."""
    r = min(height * 0.36, width * 0.2)
    cx, cy = left + width / 2, top + height / 2 + r * 0.1
    d = r * 0.62
    centres = [(cx, cy - d), (cx - d * 0.95, cy + d * 0.55), (cx + d * 0.95, cy + d * 0.55)]
    spec = BLOCKS['3c']
    colors = ['#2F6F9F', accent, '#C0392B']
    out = ['<!-- framework 3c venn -->']
    for (x, y), color in zip(centres, colors):
        rgb = tuple(int(color.lstrip('#')[k:k + 2], 16) for k in (0, 2, 4))
        out.append(_box(x - r, y - r, 2 * r, 2 * r, f'rgba({rgb[0]},{rgb[1]},{rgb[2]},0.10)', r, f';border:2px solid {color}'))
    # each circle's notes where it does not overlap: above, lower left, lower right
    # boxes whose corners stay inside their own circle and outside the other two (checked for d = 0.62 r)
    spots = [(cx - r * 0.55, cy - d - r * 0.86, r * 1.1, r * 0.56),
             (cx - d * 0.95 - r * 0.78, cy + d * 0.55 - r * 0.05, r * 0.9, r * 0.62),
             (cx + d * 0.95 - r * 0.12, cy + d * 0.55 - r * 0.05, r * 0.9, r * 0.62)]
    for (mark, ko, en, _), item, (x, y, w, h), color in zip(spec, items[:3], spots, colors):
        title, lines = _parse(item)
        out.append(_text(x, y, w, 26, title or f'{ko} {en}', 16, _mix(color, INK, 0.35), True, 'center'))
        out.append(_bullets(x + 4, y + 30, w - 8, h - 30, lines, sizes=(14, 13, 12, 11)))
    title, lines = _parse(items[3])
    kw, kh = r * 1.0, r * 0.5
    out.append(_box(cx - kw / 2, cy - kh / 2 + r * 0.08, kw, kh, accent, kh / 2))
    out.append(_text(cx - kw / 2, cy - kh / 2 + r * 0.08 + 4, kw, 22, title or '핵심 성공 요인', 13, _ink(accent), True, 'center'))
    out.append(_text(cx - kw / 2 + 8, cy + r * 0.08, kw - 16, kh / 2 - 6, '; '.join(lines)[:40], 12, _ink(accent), False, 'center'))
    return '\n'.join(out)


NOTE_COLORS = ['#FFF1A8', '#FFD9E2', '#D6ECFF', '#DDF3D8', '#FFE2C2']


def _notes(x, y, w, h, lines, seed):
    """Each line a sticky note (a tinted square with its words inside), two across when the block is wide."""
    if not lines:
        return ''
    cols = 2 if w >= 190 else 1
    gap = 8
    nw = (w - gap * (cols - 1)) / cols
    rows = math.ceil(len(lines) / cols)
    nh = min(64, (h - gap * (rows - 1)) / rows)
    size = 13 if nh >= 44 else 12 if nh >= 34 else 11
    lh = round(size * 1.3)
    out = []
    for n, line in enumerate(lines):
        nx, ny = x + (n % cols) * (nw + gap), y + (n // cols) * (nh + gap)
        sid = f'note-{seed}-{n}'
        out.append(_box(nx, ny, nw, nh, NOTE_COLORS[(seed + n) % len(NOTE_COLORS)], 3,
                        ';box-shadow:rgba(0,0,0,0.12) 0px 2px 4px').replace('<div ', f'<div id="{sid}" ', 1))
        per = max(3, int((nw - 12) / (size * 0.93)))
        k = min(math.ceil(len(line) / per), max(1, int((nh - 6) // lh)))
        out.append(f'<p data-pptx="text" data-in="{sid}" style="position:absolute;margin:0;left:{nx + 6:.0f}px;'
                   f'top:{ny + (nh - lh * k) / 2:.0f}px;width:{nw - 12:.0f}px;height:{lh * k}px;font-size:{size}px;'
                   f'line-height:{lh}px;color:{INK};text-align:center">{escape(line)}</p>')
    return '\n'.join(out)


def _canvas(kind, items, left, top, width, height, accent, notes=False):
    spec, grid = BLOCKS[kind], (CANVAS if kind == 'bmc' else LEAN)
    if len(items) != len(spec):
        raise ValueError(f'{kind}는 칸 {len(spec)}개가 필요합니다(순서대로): ' + ', '.join(s[1] for s in spec))
    cw, rh, gap = width / 10, height / 4, 8
    out = [f'<!-- framework {kind} -->']
    centre = 3  # value proposition: the accent block
    for i, ((_, ko, en, _), item, (c, r, cs, rs)) in enumerate(zip(spec, items, grid)):
        out.append(_step(i + 1))
        title, lines = _parse(item)
        x, y = left + c * cw + gap / 2, top + r * rh + gap / 2
        w, h = cs * cw - gap, rs * rh - gap
        title, hot = _focus(title)
        fill = _mix('#FFFFFF', accent, 0.16) if i == centre else '#F3F5F7'
        out.append(_box(x, y, w, h, fill, 8, f';border:2.5px solid {accent}' if hot else ''))
        out.append(_text(x + 12, y + 10, w - 24, 26, title or ko, 15, accent if i == centre else INK, True))
        out.append(_text(x + 12, y + 34, w - 24, 18, en, 10, MUTED))
        if notes:  # workshop look: one sticky note per line
            out.append(_notes(x + 10, y + 58, w - 20, h - 66, lines, i))
        else:
            out.append(_bullets(x + 12, y + 58, w - 24, h - 66, lines, sizes=(16, 15, 14, 13, 12, 11)))
    return '\n'.join(out)


def _forces(items, left, top, width, height, accent):
    spec = BLOCKS['5forces']
    if len(items) != 5:
        raise ValueError('5forces는 5개 항목입니다(순서대로): ' + ', '.join(s[1] for s in spec))
    bw, bh = width * 0.27, height * 0.3
    cx, cy = left + width / 2, top + height / 2
    places = [(cx - bw * 0.6, cy - bh * 0.6, bw * 1.2, bh * 1.2), (cx - bw / 2, top, bw, bh), (cx - bw / 2, top + height - bh, bw, bh),
              (left, cy - bh / 2, bw, bh), (left + width - bw, cy - bh / 2, bw, bh)]
    out = ['<!-- framework 5forces -->']
    power = {}
    for i, ((_, ko, en, _), item, (x, y, w, h)) in enumerate(zip(spec, items, places)):
        out.append(_step(i + 1))
        title, lines = _parse(item)
        level = None
        if lines and lines[0][:3] in ('[상]', '[중]', '[하]'):  # "[상] 전환 비용 낮음; ..." rates the force itself
            level, lines = lines[0][1], ([lines[0][3:].strip()] if lines[0][3:].strip() else []) + lines[1:]
        power[i] = level
        sid = f'f5-{i}'
        fill = _mix('#FFFFFF', accent, 0.16) if i == 0 else '#F3F5F7'
        out.append(_box(x, y, w, h, fill, 10).replace('<div ', f'<div id="{sid}" ', 1))
        out.append(_text(x + 14, y + 10, w - 28 - (70 if level else 0), 26, title or ko, 16, accent if i == 0 else INK, True))
        out.append(_text(x + 14, y + 34, w - 28, 18, en, 10, MUTED))
        if level:
            color = {'상': '#B3261E', '중': '#8A5300', '하': '#245B87'}[level]
            out.append(_box(x + w - 78, y + 12, 64, 24, color, 12))
            out.append(_text(x + w - 78, y + 12, 64, 24, f'강도 {level}', 12, '#FFFFFF', True, 'center'))
        room = 40 if i == 0 else 0  # the centre keeps room for the attractiveness badge
        out.append(_bullets(x + 14, y + 58, w - 28, h - 66 - room, lines, sizes=(16, 15, 14, 13, 12)))
    if all(power.values()):  # every force rated: the industry's pull, stronger forces making it less attractive
        score = sum({'상': 3, '중': 2, '하': 1}[v] for v in power.values())
        word, color = (('낮음', '#B3261E') if score >= 12 else ('보통', '#8A5300') if score >= 9 else ('높음', '#17734A'))
        x, y, w, h = places[0]
        out.append(_box(x + w / 2 - 70, y + h - 34, 140, 26, '#FFFFFF', 13, f';border:1.5px solid {color}'))
        out.append(_text(x + w / 2 - 70, y + h - 34, 140, 26, f'산업 매력도 {word}', 12, color, True, 'center'))
    for i, (a, b) in enumerate((('f5-1', 'top'), ('f5-2', 'bottom'), ('f5-3', 'left'), ('f5-4', 'right'))):
        out.append(_step(i + 2))
        side = {'top': ('bottom', 'top'), 'bottom': ('top', 'bottom'), 'left': ('right', 'left'), 'right': ('left', 'right')}[b]
        level = power[i + 1]
        width_px = {'상': 5, '중': 3, '하': 1.5}.get(level, 2)  # a stronger force, a heavier arrow
        color = {'상': '#B3261E'}.get(level, accent)
        out.append(f'<div data-pptx="connector" id="f5-a{i}" data-from="{a}" data-to="f5-0" data-from-side="{side[0]}" '
                   f'data-to-side="{side[1]}" data-width="{width_px}" style="color:{color}"></div>')
    return '\n'.join(out)


def _journey(items, left, top, width, height, accent):
    """Stages left to right; rows 행동, 접점, 감정 (a curve through scores -2..2), 불편, 기회.
    Each item: "단계|행동|접점|감정점수|불편|기회"."""
    from .sketch import _curve
    names = ['행동', '접점', '감정', '불편', '기회']
    if items and str(items[0]).startswith('#'):  # "#행동|채널|감정|고충|아이디어": the rows in this team's words
        given = [n.strip() for n in str(items[0])[1:].split('|')]
        if len(given) != 5:
            raise ValueError('행 이름은 "#행동|접점|감정|불편|기회"처럼 다섯 개입니다.')
        names, items = given, items[1:]
    stages = []
    for item in items:
        parts = [p.strip() for p in str(item).split('|')] + [''] * 6
        try:
            score = max(-2.0, min(2.0, float(parts[3] or 0)))
        except ValueError:
            raise ValueError(f'감정 점수는 -2~2 숫자입니다: {item}')
        stages.append((parts[0], parts[1], parts[2], score, parts[4], parts[5]))
    if len(stages) < 3:
        raise ValueError('고객 여정은 3단계 이상입니다: "단계|행동|접점|감정(-2~2)|불편|기회"')
    head, rows = 112, list(zip(names, (1.1, 0.8, 1.2, 1.0, 1.0)))
    role = dict(zip(names, ('행동', '접점', '감정', '불편', '기회')))  # what each row holds, whatever it is called
    unit = (height - 48 - 8 * len(rows)) / sum(r for _, r in rows)
    cw = (width - head) / len(stages)
    out = ['<!-- framework journey -->']
    for i, (name, *_rest) in enumerate(stages):  # stage headers: chevrons
        fill = _mix('#FFFFFF', accent, 0.12 + 0.28 * i / max(len(stages) - 1, 1))  # light tints, dark text, deepening
        out.append(f'<div data-pptx="shape" data-shape="chevron" style="position:absolute;left:{left + head + i * cw:.0f}px;'
                   f'top:{top:.0f}px;width:{cw + 14:.0f}px;height:40px;background:{fill};--tip:16px"></div>')
        out.append(_text(left + head + i * cw + 18, top, cw - 22, 40, name, 15, _ink(fill), True, 'center'))
    y = top + 48
    points = []
    for r, (label, weight) in enumerate(rows):
        out.append(_step(r + 1))
        h = unit * weight
        out.append(_box(left, y, head - 10, h, '#F3F5F7', 8))
        out.append(_text(left + 10, y, head - 30, h, label, 15, INK, True))
        for i, stage in enumerate(stages):
            x = left + head + i * cw
            if role[label] == '감정':
                points.append((x + cw / 2, y + h / 2 - stage[3] / 2 * (h / 2 - 14)))
                continue
            text = {'행동': stage[1], '접점': stage[2], '불편': stage[4], '기회': stage[5]}[role[label]]
            tint = {'불편': '#FBEDEC', '기회': _mix('#FFFFFF', accent, 0.1)}.get(role[label], '#FFFFFF')
            out.append(_box(x + 4, y, cw - 8, h, tint, 6, ';border:1px solid #E1E5EA'))
            out.append(_bullets(x + 12, y + 8, cw - 24, h - 14, [t.strip() for t in text.split(';') if t.strip()],
                                sizes=(14, 13, 12, 11)))
        if role[label] == '감정':
            out.append(_box(left + head, y + h / 2, width - head, 1, '#C9D1D9'))  # neutral line
            x0, y0 = left + head, y
            rel = [(px - x0, py - y0) for px, py in points]
            out.append(f'<i data-pptx="vector" aria-label="감정 곡선" style="position:absolute;left:{x0:.0f}px;top:{y0:.0f}px;'
                       f'width:{width - head:.0f}px;height:{h:.0f}px;display:block;color:{accent}"><svg viewBox="0 0 {width - head:.1f} {h:.1f}" '
                       f'width="100%" height="100%" style="display:block"><path d="{_curve(rel)}" fill="none" stroke="currentColor" '
                       f'stroke-width="3" stroke-linecap="round"/></svg></i>')
            low = min(range(len(stages)), key=lambda k: stages[k][3])
            for k, ((px, py), stage) in enumerate(zip(points, stages)):
                c = '#1E8E5A' if stage[3] > 0.3 else '#C0392B' if stage[3] < -0.3 else '#8C96A1'
                face = 'smile' if stage[3] > 0.3 else 'frown' if stage[3] < -0.3 else 'meh'
                out.append(_box(px - 14, py - 14, 28, 28, '#FFFFFF', 14, f';border:2px solid {c}'))
                out.append(_icon(px - 10, py - 10, 20, face, c, 2.2))
                if k == low and stage[3] < 0:  # the moment that most needs fixing
                    above = py - 14 - 26 > y
                    out.append(_text(px - 60, (py - 42) if above else (py + 16), 120, 22, '최대 불편', 12, '#B3261E', True, 'center'))
        y += h + 8
    return '\n'.join(out)


def _okr(items, left, top, width, height, accent):
    """Objectives and key results. The first item is an objective ("목표|이유"); "O:" starts another one. A key
    result is "결과|현재|목표[|시작값][|담당]" ("↓" after the target: lower is better). With a starting value the
    progress is how far it has come from there, (현재−시작)/(목표−시작), not 현재/목표, which flatters a KR that
    started high. Bars follow the usual OKR reading (0.7 and up on track, 0.4 to 0.7 at risk, below off track); an
    objective with fewer than two or more than five key results is reported."""
    if len(items) < 2:
        raise ValueError('okr는 "목표|설명" 다음에 "핵심 결과|현재|목표"를 하나 이상 줍니다.')
    groups = []
    for n, item in enumerate(items):
        text = str(item).strip()
        if n == 0 or text[:2] in ('O:', 'o:') or text.startswith('목표:'):
            body = text.split(':', 1)[1] if n and ':' in text[:3] else text
            groups.append(([p.strip() for p in body.split('|')] + [''], []))
        else:
            parts = [p.strip() for p in text.split('|')] + ['', '', '']
            lower = parts[2].endswith('↓') or parts[2].startswith(('≤', '<='))  # "0.8↓": lower is better (defects, cost)
            try:
                now, goal = float(parts[1].replace(',', '') or 0), float(parts[2].strip('↓≤<= ').replace(',', '') or 100)
            except ValueError:
                raise ValueError(f'핵심 결과의 현재·목표는 숫자입니다(낮을수록 좋으면 목표에 ↓): {item}')
            base, owner = None, ''
            for extra in (x for x in parts[3:] if x):  # a number is the starting value, words are the owner
                try:
                    value = float(extra.replace(',', ''))
                except ValueError:
                    owner = owner or extra
                    continue
                base = value if base is None else base
            groups[-1][1].append((parts[0], now, goal, owner, lower, base))
    if any(not krs for _, krs in groups):
        raise ValueError('목표마다 핵심 결과("결과|현재|목표")가 하나 이상 필요합니다.')

    def ratio(now, goal, base, lower):
        if base is not None and goal != base:  # the distance covered from the start, either direction
            return max(0.0, min(1.0, (now - base) / (goal - base)))
        if lower:
            return min(1.0, goal / now) if now else 1.0
        return max(0.0, min(1.0, now / goal)) if goal else 0.0

    band = 92 if len(groups) == 1 else 60
    gap = 10
    total = sum(len(krs) for _, krs in groups)
    rh = min(96, (height - len(groups) * (band + 14) - gap * (total - len(groups))) / total)
    status = lambda r: (('정상', '#17734A') if r >= 0.7 else ('주의', '#8A5300') if r >= 0.4 else ('위험', '#B3261E'))
    counts = [f'O{g + 1} KR {len(krs)}개' for g, (_, krs) in enumerate(groups) if not 2 <= len(krs) <= 5]
    every = [ratio(now, goal, base, low) for _, krs in groups for _, now, goal, _, low, base in krs]
    out = [f'<!-- framework okr: {len(groups)} objectives, {total} key results; average {sum(every) / len(every):.0%}'
           f'{"; check: " + ", ".join(counts) + " (2~5개 권장)" if counts else ""} -->']
    y, k = top, 0
    for g, (obj, krs) in enumerate(groups):
        out.append(_box(left, y, width, band, accent, 12))
        ratios = [ratio(now, goal, base, low) for _, now, goal, _, low, base in krs]
        avg = round(sum(ratios) / len(ratios) * 100)
        flag = f' · KR {len(krs)}개(2~5개 권장)' if not 2 <= len(krs) <= 5 else ''
        out.append(_text(left + 24, y + 8, width * 0.6, 24, 'OBJECTIVE' + (f' {g + 1}' if len(groups) > 1 else '')
                         + f' · 평균 진척 {avg}%{flag}', 13, _mix('#FFFFFF', accent, 0.18), True))
        out.append(_text(left + 24, y + (34 if band > 60 else 26), width * 0.6, band - (44 if band > 60 else 30), obj[0],
                         26 if band > 60 else 20, _ink(accent), True))
        if obj[1]:
            out.append(_text(left + width * 0.62, y + (34 if band > 60 else 26), width * 0.38 - 24, band - (44 if band > 60 else 30),
                             obj[1], 15 if band > 60 else 13, _mix(_ink(accent), accent, 0.2), False, 'right'))
        y += band + 14
        for name, now, goal, owner, lower, base in krs:
            k += 1
            out.append(_step(k))
            r = ratio(now, goal, base, lower)
            word, color = status(r)
            out.append(_box(left, y, width, rh, '#F3F5F7', 10))
            out.append(_text(left + 20, y + 6, 80, 24, f'KR {k}', 13, accent, True))
            if owner:
                out.append(_text(left + width * 0.3, y + 6, width * 0.22, 24, owner, 12, MUTED, False, 'right'))
            out.append(_text(left + 20, y + 28, width * 0.5, rh - 34, name, 17 if rh >= 64 else 15, INK, True))
            out.append(progress(round(r * 100), left + width * 0.55, y + rh / 2 - 2, width * 0.42, 14, color))
            num = lambda v: f'{v:,.0f}' if v == int(v) and abs(v) >= 1000 else f'{v:g}'  # 12,000 not 12000
            path = (f'{num(base)} → ' if base is not None else '') + f'{num(now)} / {"≤" if lower else ""}{num(goal)}'
            out.append(_wrap(left + width * 0.55, y + 6, width * 0.42, 22, f'{path} · {word}', (13, 12, 11), color, True))
            y += rh + gap
        y += 4
    return '\n'.join(out)


KINDS = ('swot', 'tows', '3c', '4p', 'pest', '5forces', 'bmc', 'lean', 'journey', 'okr', 'asis', 'tree', 'kpitree', 'risk',
         'raci', 'bcg', 'ansoff', 'valuechain', 'fishbone', 'positioning', 'stakeholder', '7s', 'persona', 'empathy', 'gap', 'minto',
         'decision', 'bsc', 'roadmap', 'pricing', 'golden', 'vpc', 'tam', 'aarrr', 'priority', 'moscow', 'scenario', 'ipa', 'errc', 'canvas', 'stp', 'pdca', '5why',
         'pareto', 'breakeven', 'logic')


def framework(kind, items, left=64, top=170, width=1152, height=480, accent='#1F3A68', notes=False, plain=False,
              fourc=False, takeaway=None, source=None, reveal=False, fit=True):
    """notes: canvases as sticky notes; plain: SWOT without the axes; fourc: 4P with the customer's 4C;
    takeaway: the one-line conclusion under the frame; source: where the facts come from. fit: in an area smaller
    than the frame is measured to need (pptkit/panel_fit.json), draw it at that size and scale it down whole."""
    if kind not in KINDS:
        raise ValueError(f'프레임워크는 {", ".join(KINDS)} 중 하나입니다.')
    reserve = (64 if takeaway else 0) + (24 if source else 0)
    box_h = height - reserve
    mode = 'priority-rice' if kind == 'priority' and items and all(len(str(i).split('|')) >= 5 for i in items) else kind
    dw, dh, scale = _shrink(mode, width, box_h) if fit else (width, box_h, 1.0)  # RICE is a ranked list, measured on its own
    if scale < 1:  # a panel smaller than this frame is known to fit: draw it where it fits, then shrink it whole
        x0 = left + (width - dw * scale) / 2  # centred across the area
        frag = _scale(_draw(kind, items, x0, top, dw, dh, accent, notes, plain, fourc), x0, top, scale)
        frag = re.sub(r' -->', f'; scaled {scale:.0%} to fit {width:.0f}x{box_h:.0f} -->', frag, count=1)
    elif (dw, dh) != (width, box_h):  # known to fit a slightly smaller footprint: drawn there, centred across
        frag = _draw(kind, items, left + (width - dw) / 2, top, dw, dh, accent, notes, plain, fourc)
    else:
        frag = _draw(kind, items, left, top, width, box_h, accent, notes, plain, fourc)
    last = max([int(n) for n in re.findall(r'<!--step:(\d+)-->', frag)] or [0])
    out = [_reveal(frag, reveal)]  # --reveal: blocks, levels or ranks appear click by click in the slide show
    if takeaway:  # in the room short cards leave, else at the bottom of the area
        free = re.search(r'free below from top (\d+)', frag)
        y = int(free.group(1)) if free else top + height - reserve + 14
        band = (_box(left, y, width, 1, '#C9D1D9') + _text(left, y + 16, 110, 30, '시사점', 15, _mix(accent, INK, 0.2), True)
                + _text(left + 120, y + 12, width - 120, 36, takeaway, 20, INK, True))
        out.append(_reveal(_step(last + 1) + band, reveal))  # the conclusion comes last
    if source:
        out.append(_text(left, top + height - 20, width, 20, f'자료: {source}', 12, MUTED))
    return '\n'.join(out)


_FITS = {}


def _contrast(a, b):
    """WCAG contrast ratio of two hex colours."""
    def lum(c):
        c = c.lstrip('#')
        ch = [int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        ch = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in ch]
        return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2]
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _shrink(kind, width, height):
    """How to draw a frame in (width, height), from the sizes it was measured to fit (pptkit/panel_fit.json):
    (width, height, 1.0) when it fits this area; else the biggest measured fit inside the area, drawn as is;
    else (w, h, s): drawn at the closest measured fit and shrunk by s. Frames are not always better off bigger
    (a taller plot squeezes the list beside it), so the area is judged at the measured cell just inside it."""
    if not _FITS:
        import json
        from pathlib import Path
        try:
            table = json.loads((Path(__file__).parent / 'panel_fit.json').read_text(encoding='utf-8'))
        except (OSError, ValueError):
            table = {}
        _FITS['_sizes'] = [tuple(int(v) for v in size.split('x')) for size in table]
        for size, kinds in table.items():
            w, h = (int(v) for v in size.split('x'))
            for k in kinds:
                _FITS.setdefault(k, []).append((w, h))
    fits = _FITS.get(kind, []) + [(1152, 480)]  # every frame is drawn for the full content area
    sizes = _FITS.get('_sizes', []) + [(1152, 480)]
    below = [sz for sz in sizes if sz[0] <= width + 4 and sz[1] <= height + 4]
    if below and max(below, key=lambda sz: (min(sz[0] / width, sz[1] / height), sz[0] * sz[1])) in fits:
        return width, height, 1.0
    inside = [sz for sz in fits if sz[0] <= width + 4 and sz[1] <= height + 4]
    if inside:  # a smaller footprint it is known to fit, at full size
        w, h = max(inside, key=lambda sz: sz[0] * sz[1])
        return min(w, width), min(h, height), 1.0
    w, h = max(fits, key=lambda sz: min(1.0, width / sz[0], height / sz[1]))
    return w, h, min(1.0, width / w, height / h)  # drawn exactly at a measured fit, then shrunk


def _draw(kind, items, left, top, width, height, accent, notes, plain, fourc):
    if kind == 'swot':
        return _cards(kind, items, left, top, width, height, accent, 2) if plain else _swot(items, left, top, width, height, accent)
    if kind == 'tows':
        return _tows(items, left, top, width, height, accent)
    if kind == '3c':
        return _venn(items, left, top, width, height, accent) if len(items) == 4 else _cards(kind, items, left, top, width, height, accent, 3)
    if kind == '4p':
        return _cards(kind, items, left, top, width, height, accent, 4, fourc)
    if kind == 'pest':
        return _cards(kind, items, left, top, width, height, accent, 4 if len(items) == 4 else 3)
    if kind in ('bmc', 'lean'):
        return _canvas(kind, items, left, top, width, height, accent, notes)
    if kind == '5forces':
        return _forces(items, left, top, width, height, accent)
    if kind == 'journey':
        return _journey(items, left, top, width, height, accent)
    if kind in ('tree', 'kpitree'):
        return _tree(items, left, top, width, height, accent, kind == 'kpitree')
    more = {'asis': _asis, 'risk': _risk, 'raci': _raci, 'bcg': _bcg, 'ansoff': _ansoff, 'valuechain': _valuechain,
            'fishbone': _fishbone, 'positioning': _positioning, 'stakeholder': _stakeholder, '7s': _7s, 'persona': _persona,
            'empathy': _empathy, 'gap': _gap, 'minto': _minto, 'decision': _decision, 'bsc': _bsc, 'roadmap': _roadmap,
            'pricing': _pricing, 'golden': _golden, 'vpc': _vpc, 'tam': _tam, 'aarrr': _aarrr, 'priority': _priority,
            'scenario': _scenario, 'ipa': _ipa, 'errc': _errc, 'canvas': _strategy, 'stp': _stp, 'pdca': _pdca,
            '5why': _five_why, 'pareto': _pareto, 'breakeven': _breakeven, 'logic': _logic, 'moscow': lambda *a: _roadmap(*a, moscow=True)}
    if kind in more:
        return more[kind](items, left, top, width, height, accent)
    return _okr(items, left, top, width, height, accent)


# ---------- more frameworks: AS-IS/TO-BE, logic and KPI trees, risk matrix, RACI, BCG, Ansoff, value chain, fishbone ----------

def _vertical(x, y, w, h, text, size=13, color=INK):
    """An axis title down a narrow column: one character per line, centred in the slot."""
    lh = round(size * 1.25)
    chars = [escape(c) for c in str(text) if c.strip()]
    top = y + (h - lh * len(chars)) / 2
    return (f'<p data-pptx="text" style="position:absolute;margin:0;left:{x:.0f}px;top:{top:.0f}px;width:{w:.0f}px;'
            f'height:{lh * len(chars)}px;font-size:{size}px;line-height:{lh}px;color:{color};font-weight:700;text-align:center">'
            + '<br>'.join(chars) + '</p>')


def _asis(items, left, top, width, height, accent):
    """Rows "구분|현재(AS-IS)|개선(TO-BE)[|효과]": grey now, an arrow, the improvement in the accent."""
    raw = [[p.strip() for p in str(i).split('|')] for i in items]
    tasks = any(len(r) >= 5 for r in raw)  # "구분|현재|과제|개선|효과": the work between now and then gets a column
    rows = []
    for r in raw:
        r = r + [''] * 5
        rows.append((r[0], r[1], r[2], r[3], r[4]) if tasks else (r[0], r[1], '', r[2], r[3]))
    if not rows or any(not r[1] or not r[3] for r in rows):
        raise ValueError('asis 항목은 "구분|현재|개선[|효과]" 또는 과제 열이 있는 "구분|현재|과제|개선|효과"입니다.')
    lab, arrow, head, gap = width * 0.14, 46, 40, 10
    mid = width * 0.2 if tasks else 0
    cw = (width - lab - arrow - gap * 2 - mid - (arrow if tasks else 0)) / 2
    rh = min(120, (height - head - gap * len(rows)) / len(rows))
    xa = left + lab + gap
    xt = xa + cw + arrow
    xb = (xt + mid + arrow) if tasks else (xa + cw + arrow)
    out = ['<!-- framework asis -->', _box(xa, top, cw, head - 6, '#5B6570', 8),
           _text(xa, top, cw, head - 6, 'AS-IS 현재', 16, '#FFFFFF', True, 'center'),
           _box(xb, top, cw, head - 6, accent, 8), _text(xb, top, cw, head - 6, 'TO-BE 개선', 16, _ink(accent), True, 'center')]
    if tasks:
        out += [_box(xt, top, mid, head - 6, _mix('#FFFFFF', accent, 0.3), 8),
                _text(xt, top, mid, head - 6, '개선 과제', 16, INK, True, 'center')]
    for n, (name, now, task, new, effect) in enumerate(rows):
        out.append(_step(n + 1))
        y = top + head + n * (rh + gap)
        out.append(_box(left, y, lab, rh, '#EEF1F4', 8))
        out.append(_text(left + 8, y, lab - 16, rh, name, 16, INK, True, 'center'))
        out.append(_box(xa, y, cw, rh, '#F3F5F7', 8))
        out.append(_bullets(xa + 14, y + 12, cw - 28, rh - 20, [t.strip() for t in now.split(';') if t.strip()], MUTED,
                            sizes=(17, 16, 15, 14, 13, 12)))
        for ax in ([xa + cw, xt + mid] if tasks else [xa + cw]):
            out.append(f'<div data-pptx="shape" data-shape="arrow-right" style="position:absolute;left:{ax + 8:.0f}px;'
                       f'top:{y + rh / 2 - 14:.0f}px;width:{arrow - 16:.0f}px;height:28px;background:{_mix("#FFFFFF", accent, 0.45)}"></div>')
        if tasks:
            out.append(_box(xt, y, mid, rh, '#FFFFFF', 8, f';border:1.5px solid {_mix("#FFFFFF", accent, 0.6)}'))
            out.append(_bullets(xt + 12, y + 12, mid - 24, rh - 20, [t.strip() for t in task.split(';') if t.strip()],
                                sizes=(15, 14, 13, 12)))
        out.append(_box(xb, y, cw, rh, _mix('#FFFFFF', accent, 0.1), 8, f';border:1.5px solid {_mix("#FFFFFF", accent, 0.5)}'))
        space = 120 if effect else 0
        out.append(_bullets(xb + 14, y + 12, cw - 28 - space, rh - 20, [t.strip() for t in new.split(';') if t.strip()],
                            sizes=(17, 16, 15, 14, 13, 12)))
        if effect:  # the gain, where the eye ends the row
            out.append(_box(xb + cw - 124, y + rh / 2 - 20, 110, 40, accent, 20))
            out.append(_text(xb + cw - 124, y + rh / 2 - 20, 110, 40, effect, 13, _ink(accent), True, 'center'))
    return '\n'.join(out)


def _tree_nodes(items, fields=1):
    """Paths "뿌리 > 가지 > 잎|값|…" -> nodes in order with parent links; one root."""
    nodes, index = [], {}
    for item in items:
        parts = [p.strip() for p in str(item).split('|')]
        path = [p.strip() for p in parts[0].split('>') if p.strip()]
        extra = parts[1:] + [''] * fields
        parent = None
        for depth, name in enumerate(path):
            key = tuple(path[:depth + 1])
            if key not in index:
                index[key] = len(nodes)
                nodes.append({'name': name, 'depth': depth, 'parent': parent, 'kids': [], 'extra': [''] * fields})
                if parent is not None:
                    nodes[parent]['kids'].append(index[key])
            parent = index[key]
        nodes[parent]['extra'] = extra[:fields]
    roots = [n for n in nodes if n['parent'] is None]
    if len(roots) != 1:
        raise ValueError('트리는 뿌리가 하나여야 합니다: 모든 경로를 같은 이름으로 시작하세요("매출 > 고객 수 > 신규").')
    return nodes


def _tree(items, left, top, width, height, accent, kpi=False):
    """Logic (issue) tree left to right, or a KPI tree (value, change, the operator that joins a node's children).
    Connectors are glued, so boxes can be moved in PowerPoint. A name ending in * is highlighted."""
    nodes = _tree_nodes(items, 3 if kpi else 1)
    depth = max(n['depth'] for n in nodes) + 1
    if depth > 5:
        raise ValueError('트리는 5단계까지입니다.')
    leaves = [i for i, n in enumerate(nodes) if not n['kids']]
    gapx = 56 if kpi else 44
    colw = (width - gapx * (depth - 1)) / depth
    slot = height / len(leaves)
    noted = not kpi and any(nodes[i]['extra'][0] for i in leaves)
    bh = min(76 if kpi else 56, slot - (28 if noted else 10))
    if bh < 30:
        raise ValueError(f'잎이 {len(leaves)}개라 칸이 너무 낮습니다. --height를 키우거나 가지를 묶으세요.')
    centre = {}
    for k, i in enumerate(leaves):
        centre[i] = top + slot * (k + 0.5)
    for i in sorted(range(len(nodes)), key=lambda i: -nodes[i]['depth']):
        if nodes[i]['kids']:
            centre[i] = sum(centre[c] for c in nodes[i]['kids']) / len(nodes[i]['kids'])
    out = [f'<!-- framework {"kpitree" if kpi else "tree"}: {len(nodes)} nodes, {depth} levels -->']
    for i, n in enumerate(nodes):
        out.append(_step(n['depth'] + 1))
        x, y = left + n['depth'] * (colw + gapx), centre[i] - bh / 2
        star = n['name'].endswith('*')
        name = n['name'].rstrip('*').strip()
        if n['depth'] == 0:
            fill, ink, border = accent, _ink(accent), ''
        elif star:
            fill, ink, border = _mix('#FFFFFF', accent, 0.22), INK, f';border:2px solid {accent}'
        else:
            fill, ink, border = ('#F3F5F7' if n['kids'] else '#FFFFFF'), INK, ';border:1px solid #D5DBE1'
        sid = f'tr-{i}'
        out.append(_box(x, y, colw, bh, fill, 8, border).replace('<div ', f'<div id="{sid}" ', 1))
        if kpi:
            value, change = n['extra'][0], n['extra'][1]
            out.append(_text(x + 10, y + 6, colw - 20, 22, name, 14, ink, True, 'center'))
            if value:
                out.append(_text(x + 10, y + 28, colw - 20, 26, value, 19, ink, True, 'center'))
            if change:
                up = change.strip().startswith('+')
                c = ('#B3D9C4' if n['depth'] == 0 else '#17734A') if up else ('#F2B8B5' if n['depth'] == 0 else '#B3261E')
                out.append(_text(x + 10, y + bh - 24, colw - 20, 20, change, 12, c, True, 'center'))
        else:
            note = n['extra'][0] if not n['kids'] else ''
            if note:  # the evidence for a leaf, under its box
                out.append(_text(x, y + bh + 1, colw, 16, note, 11, MUTED, False, 'center'))
            size = 16 if n['depth'] == 0 else 14
            lines = max(1, math.ceil(len(name) / max(4, int((colw - 20) / (size * 0.95)))))
            lh = round(size * 1.35)
            out.append(f'<p data-pptx="text" data-in="{sid}" style="position:absolute;margin:0;left:{x + 10:.0f}px;'
                       f'top:{centre[i] - lh * lines / 2:.0f}px;width:{colw - 20:.0f}px;height:{lh * lines}px;font-size:{size}px;'
                       f'line-height:{lh}px;color:{ink};font-weight:{700 if n["depth"] == 0 or star else 500};text-align:center">'
                       f'{escape(name)}</p>')
        if n['parent'] is not None:
            px = left + nodes[n['parent']]['depth'] * (colw + gapx) + colw
            out.append(f'<div data-pptx="connector" id="tr-a{i}" data-from="tr-{n["parent"]}" data-to="{sid}" data-from-side="right" '
                       f'data-to-side="left" data-mid="{px + gapx / 2:.1f}" data-width="1.5" data-arrow="none" style="color:#9AA3AD"></div>')
    if kpi:  # the operator between siblings, on their shared trunk
        for i, n in enumerate(nodes):
            op = n['extra'][2] if n['kids'] else ''
            for a, b in zip(n['kids'], n['kids'][1:]):
                if not op:
                    break
                out.append(_step(n['depth'] + 2))
                ox = left + n['depth'] * (colw + gapx) + colw + gapx / 2
                oy = (centre[a] + centre[b]) / 2
                out.append(_box(ox - 13, oy - 13, 26, 26, '#FFFFFF', 13, f';border:1.5px solid {accent}'))
                out.append(_text(ox - 13, oy - 13, 26, 26, op, 15, accent, True, 'center'))
    if kpi:  # do the numbers add up? children multiplied (x) or added (+) against the parent, 5 % slack
        wrong = []
        for i, n in enumerate(nodes):
            op = n['extra'][2]
            if not n['kids'] or op not in ('×', 'x', '*', '+'):
                continue
            parent, kids = _num(n['extra'][0]), [_num(nodes[c]['extra'][0]) for c in n['kids']]
            if not parent or None in kids:
                continue
            calc = sum(kids) if op == '+' else math.prod(kids)
            if abs(calc / parent - 1) > 0.05:
                wrong.append(n['name'])
                x = left + n['depth'] * (colw + gapx)
                out.append(_text(x, centre[i] + bh / 2 + 2, colw, 16, f'⚠ 하위 계산과 {abs(calc / parent - 1) * 100:.0f}% 차이',
                                 11, '#B3261E', True, 'center'))
        out[0] = out[0].replace(' -->', f'; numbers {"check: " + ", ".join(wrong) if wrong else "add up"} -->')
    return '\n'.join(out)


def _risk(items, left, top, width, height, accent):
    """Risk heat map: "리스크|가능성 1-5|영향 1-5[|대응[|담당][|대응 후 가능성,영향]]", numbered by score on a 5x5 grid
    (3x3 for 상·중·하), the list at the right. With "2,3" after the response, a hollow circle shows where the risk
    lands once handled, a dashed line leads there, and the total exposure before and after sits under the list."""
    risks = []
    level = lambda v: min(5, max(1, int(float(str(v).replace('상', '3').replace('중', '2').replace('하', '1')))))
    for item in items:
        p = [x.strip() for x in str(item).split('|')] + ['', '', '']
        try:
            li, im = level(p[1]), level(p[2])
            after, owner = None, ''
            for extra in p[4:]:
                if re.fullmatch(r'[1-5상중하]\s*,\s*[1-5상중하]', extra):
                    after = tuple(level(v) for v in extra.split(','))
                elif extra:
                    owner = extra
        except ValueError:
            raise ValueError(f'리스크 항목은 "이름|가능성(1-5)|영향(1-5)[|대응|담당|대응 후 가능성,영향]"입니다: {item}')
        risks.append((p[0], li, im, p[3], owner, after))
    risks.sort(key=lambda r: -r[1] * r[2])  # numbered by rank: 1 is the risk to handle first
    g = 3 if max(max(r[1], r[2]) for r in risks) <= 3 else 5  # 상·중·하 (1-3) teams get a 3x3 grid
    axis = 34
    side = min(height - axis - 30, width * 0.48)
    cell = side / g
    gx, gy = left + axis + 26, top
    before = sum(r[1] * r[2] for r in risks)
    after_total = sum((r[5][0] * r[5][1]) if r[5] else r[1] * r[2] for r in risks)
    handled = any(r[5] for r in risks)
    out = [f'<!-- framework risk {g}x{g}{f"; exposure {before} → {after_total}" if handled else ""} -->']
    scale = 25 / (g * g)
    tone = lambda s: (lambda v: '#DDF3D8' if v <= 4 else '#FFF1A8' if v <= 9 else '#FFD9B3' if v <= 15 else '#F8C8C4')(s * scale)
    for li in range(1, g + 1):
        for im in range(1, g + 1):
            out.append(_box(gx + (li - 1) * cell + 2, gy + (g - im) * cell + 2, cell - 4, cell - 4, tone(li * im), 4))
    names = ['하', '중', '상'] if g == 3 else [str(k) for k in range(1, 6)]
    for k in range(1, g + 1):
        out.append(_text(gx + (k - 1) * cell, gy + side + 2, cell, 22, names[k - 1], 12, MUTED, False, 'center'))
        out.append(_text(gx - 24, gy + (g - k) * cell, 20, cell, names[k - 1], 12, MUTED, False, 'center'))
    out.append(_text(gx, gy + side + 24, side, 22, '발생 가능성 →', 13, INK, True, 'center'))
    out.append(_vertical(left, gy, axis, side, '영향도↑'))
    taken = {}

    def spot(li, im):  # risks in the same cell sit side by side
        k = taken.get((li, im), 0)
        taken[(li, im)] = k + 1
        return gx + (li - 0.5) * cell + (k % 3 - 1) * 26, gy + (g - im + 0.5) * cell + (k // 3) * 26

    for n, (name, li, im, _, _, after) in enumerate(risks, 1):
        out.append(_step(n))
        cx, cy = spot(li, im)
        dot = '#B3261E' if li * im * scale >= 15 else '#8A5300' if li * im * scale >= 10 else INK
        if after and after != (li, im):  # where it lands once handled: a hollow ring with the same number
            ax, ay = spot(*after)
            out.append(_segment(cx, cy, ax, ay, '#5B6670', f'{name} 대응 후'))
            out.append(_dot(ax, ay, 12, '#FFFFFF', f';border:2px solid {dot}'))
            out.append(_text(ax - 12, ay - 12, 24, 24, str(n), 12, dot, True, 'center'))
        out.append(_box(cx - 13, cy - 13, 26, 26, dot, 13))
        out.append(_text(cx - 13, cy - 13, 26, 26, str(n), 13, '#FFFFFF', True, 'center'))
    lx, lw = gx + side + 40, left + width - (gx + side + 40)
    rowh = min(64, (side + (0 if handled else 40)) / max(len(risks), 1))
    badge = 100 if handled else 60
    for n, (name, li, im, plan, owner, after) in enumerate(risks, 1):
        out.append(_step(n))
        y = top + (n - 1) * rowh
        score = li * im
        out.append(_box(lx, y + 6, 26, 26, INK, 13))
        out.append(_text(lx, y + 6, 26, 26, str(n), 13, '#FFFFFF', True, 'center'))
        out.append(_text(lx + 36, y + 2, lw - 50 - badge, 24, name, 15, INK, True))
        out.append(_box(lx + lw - badge - 4, y + 6, badge, 24, tone(score), 12))
        label = f'{score}점' + (f' → {after[0] * after[1]}점' if after else '')
        out.append(_text(lx + lw - badge - 4, y + 6, badge, 24, label, 12, INK, True, 'center'))
        note = ' · '.join(filter(None, ['대응: ' + plan if plan else '', '담당: ' + owner if owner else '']))
        if note:
            out.append(_text(lx + 36, y + 26, lw - 40, 22, note, 12, MUTED))
    if handled:
        cut = 1 - after_total / before if before else 0
        out.append(_text(lx, top + len(risks) * rowh + 8, lw, 24, f'대응 후 노출 점수 {before} → {after_total} (−{cut:.0%})', 14,
                         '#17734A', True))
        out.append(_text(gx, gy + side + 44, side, 18, '● 현재 ○ 대응 후', 12, MUTED, False, 'center'))
    return '\n'.join(out)


def _raci(items, left, top, width, height, accent):
    """A native table: first item "구분|역할|역할…", then "업무|R|A|C|I…". R accent, A dark, C pale, I grey."""
    rows = [[c.strip() for c in str(i).split('|')] for i in items]
    if len(rows) < 2 or any(len(r) != len(rows[0]) for r in rows):
        raise ValueError('raci는 "구분|역할1|역할2…" 다음 "업무|R|A|C|I…"로, 모든 행의 칸 수가 같아야 합니다.')
    style = {'R': (accent, _ink(accent)), 'A': (INK, '#FFFFFF'), 'C': (_mix('#FFFFFF', accent, 0.22), INK), 'I': ('#EEF1F4', MUTED)}
    broken = []  # the RACI rule: exactly one A (the one accountable) and at least one R per task
    for row in rows[1:]:
        letters = [v.upper()[:1] for v in row[1:]]
        if letters.count('A') != 1 or 'R' not in letters:
            broken.append(row[0])
    rh = min(52, height / len(rows))
    first = width * 0.3
    cw = (width - first) / (len(rows[0]) - 1)
    cells = []
    for r, row in enumerate(rows):
        tds = []
        for c, v in enumerate(row):
            w = first if c == 0 else cw
            if r == 0:
                tds.append(f'<th style="width:{w:.0f}px;background:#F3F5F7;color:{INK};font-size:14px;font-weight:700;'
                           f'text-align:{"left" if c == 0 else "center"};padding:6px 10px;border-bottom:2px solid {INK}">{escape(v)}</th>')
            elif c == 0:
                flag = '<span style="color:#B3261E;font-weight:700">⚠ </span>' if v in broken else ''
                tds.append(f'<td style="font-size:14px;color:{INK};padding:6px 10px;border-bottom:1px solid #E1E5EA">{flag}{escape(v)}</td>')
            else:
                key = v.upper()[:1]
                bg, fg = style.get(key, ('#FFFFFF', INK))
                tds.append(f'<td style="background:{bg};color:{fg};font-size:15px;font-weight:700;text-align:center;'
                           f'padding:6px;border-bottom:1px solid #FFFFFF">{escape(v)}</td>')
        cells.append(f'<tr style="height:{rh:.0f}px">' + ''.join(tds) + '</tr>')
    load = ['<td style="font-size:12px;color:#4E5968;padding:6px 10px;font-weight:700">역할별 업무량</td>']
    for c in range(1, len(rows[0])):  # how much each role carries: R and A counts
        col = [r[c].upper()[:1] for r in rows[1:]]
        load.append(f'<td style="font-size:12px;color:#4E5968;text-align:center;padding:6px">R {col.count("R")} · A {col.count("A")}</td>')
    cells.append(f'<tr style="height:{min(rh, 34):.0f}px">' + ''.join(load) + '</tr>')
    legend = ' · '.join(f'{k} {v}' for k, v in (('R', '실행'), ('A', '최종 책임'), ('C', '협의'), ('I', '공유')))
    if broken:
        legend += f' · ⚠ A가 하나가 아니거나 R이 없음: {", ".join(broken)}'
    return (f'<!-- framework raci{": check " + ", ".join(broken) if broken else ""} -->\n'
            f'<table data-pptx="table" style="position:absolute;left:{left:.0f}px;top:{top:.0f}px;width:{width:.0f}px;'
            f'height:{rh * len(rows) + min(rh, 34):.0f}px;border-collapse:collapse;font-family:var(--font)">{"".join(cells)}</table>\n'
            + _text(left, top + rh * len(rows) + min(rh, 34) + 10, width, 22, legend, 13, MUTED))


def _bcg(items, left, top, width, height, accent):
    """BCG matrix: "사업|시장 성장률(%)|상대 점유율(배)|매출[|이전 성장률|이전 점유율]". Share on a log axis, high share at
    the left as in the original; bubbles by revenue (area); split at 1.0x share and the middle of the growth range.
    Under it: each quadrant's share of revenue, and a portfolio with no cash cow, no star among several question
    marks, or a large dog share is reported."""
    units = []
    for item in items:
        p = [x.strip() for x in str(item).split('|')] + ['', '', '', '']
        try:
            was = (float(p[4]), float(p[5])) if len(p) > 5 and p[4] and p[5] else None
            units.append((p[0], float(p[1]), float(p[2]), float(p[3] or 1), was))
        except ValueError:
            raise ValueError(f'bcg 항목은 "사업|성장률(%)|상대 점유율|매출"입니다: {item}')
    axis, foot = 40, 30
    gx, gy, gw, gh = left + axis + 20, top, width - axis - 20, height - axis - foot
    lo, hi = math.log10(0.1), math.log10(10)
    sx = lambda share: gx + gw * (hi - math.log10(min(10, max(0.1, share)))) / (hi - lo)
    gmin, gmax = min(0, min(u[1] for u in units)), max(20, max(u[1] for u in units) * 1.1)
    sy = lambda g: gy + gh * (1 - (g - gmin) / (gmax - gmin))
    split = (gmin + gmax) / 2
    mx, my = sx(1.0), sy(split)
    kind = lambda u: ('스타' if u[1] >= split else '캐시카우') if u[2] >= 1 else ('물음표' if u[1] >= split else '개')
    money = sum(u[3] for u in units) or 1
    share = {q: sum(u[3] for u in units if kind(u) == q) / money for q in ('스타', '캐시카우', '물음표', '개')}
    count = {q: sum(kind(u) == q for u in units) for q in share}
    checks = (['캐시카우 없음: 투자 재원 확인'] if not count['캐시카우'] else []) \
        + ([f'스타 없이 물음표 {count["물음표"]}개: 키울 사업 선택'] if count['물음표'] >= 2 and not count['스타'] else []) \
        + ([f'개 매출 {share["개"]:.0%}: 철수·재편 검토'] if share['개'] >= 0.3 else [])
    out = [f'<!-- framework bcg: revenue star {share["스타"]:.0%}, cash cow {share["캐시카우"]:.0%}, question {share["물음표"]:.0%}, '
           f'dog {share["개"]:.0%}{"; check: " + "; ".join(checks) if checks else ""} -->']
    for (x0, y0, x1, y1, name, en, tint, corner) in ((gx, gy, mx, my, '스타', 'Star', 0.16, 'tl'),
                                                     (mx, gy, gx + gw, my, '물음표', 'Question mark', 0.08, 'tr'),
                                                     (gx, my, mx, gy + gh, '캐시카우', 'Cash cow', 0.1, 'bl'),
                                                     (mx, my, gx + gw, gy + gh, '개', 'Dog', 0.04, 'br')):
        out.append(_box(x0 + 2, y0 + 2, x1 - x0 - 4, y1 - y0 - 4, _mix('#FFFFFF', accent, tint), 6))
        lx = x0 + 12 if corner[1] == 'l' else x1 - 212  # the outer corner: bubbles crowd the middle lines
        ly = y0 + 8 if corner[0] == 't' else y1 - 32
        label = name if gh < 320 or gw < 600 else f'{name} {en}'  # a small plot keeps the corners short
        out.append(_text(lx, ly, 200, 24, label, 13, _mix(accent, INK, 0.3), True, 'left' if corner[1] == 'l' else 'right'))
    cw_ = 80 if gh < 320 or gw < 600 else 210
    corners = [(gx + 10, gy + 6, cw_, 28), (gx + gw - cw_ - 4, gy + 6, cw_, 28), (gx + 10, gy + gh - 34, cw_, 28),
               (gx + gw - cw_ - 4, gy + gh - 34, cw_, 28), (mx - 40, gy + gh, 80, 20)]  # quadrant names and the 1.0x tick
    out.append(_text(gx, gy + gh + 18, gw, 22, '← 상대 시장 점유율(높음 · 로그 축 · 낮음) →', 13, INK, True, 'center'))
    out.append(_vertical(left, gy, axis, gh, '시장성장률↑'))
    out.append(_text(mx - 40, gy + gh + 2, 80, 18, '1.0배', 11, MUTED, False, 'center'))
    biggest = max(u[3] for u in units)
    for n, (name, g, sh, rev, was) in enumerate(units):
        out.append(_step(n + 1))
        if was:  # last year's spot, a dashed ring and an arrow to this year
            ox, oy, nx, ny = sx(was[1]), sy(was[0]), sx(sh), sy(g)
            out.append(_box(ox - 12, oy - 12, 24, 24, '#FFFFFF', 12, ';border:1.5px solid #9AA3AD'))
            x0, y0 = min(ox, nx) - 8, min(oy, ny) - 8
            path = f'M{ox - x0:.1f} {oy - y0:.1f} L{nx - x0:.1f} {ny - y0:.1f}'
            out.append(f'<i data-pptx="vector" aria-label="{escape(name)} 이동" style="position:absolute;left:{x0:.0f}px;top:{y0:.0f}px;'
                       f'width:{abs(nx - ox) + 16:.0f}px;height:{abs(ny - oy) + 16:.0f}px;display:block;color:#7A848E">'
                       f'<svg viewBox="0 0 {abs(nx - ox) + 16:.1f} {abs(ny - oy) + 16:.1f}" width="100%" height="100%" style="display:block">'
                       f'<path d="{path}" fill="none" stroke="currentColor" stroke-width="2" stroke-dasharray="5 4"/></svg></i>')
        r = 14 + 46 * math.sqrt(rev / biggest)
        x, y = sx(sh), sy(g)
        rgb = tuple(int(accent.lstrip('#')[k:k + 2], 16) for k in (0, 2, 4))
        out.append(_box(x - r, y - r, 2 * r, 2 * r, f'rgba({rgb[0]},{rgb[1]},{rgb[2]},0.55)', r, ';border:2px solid #FFFFFF'))
        floor = my if y < my else gy + gh  # the name stays inside the bubble's own quadrant: below, above, then beside
        roof = gy if y < my else my
        nw = sum(13 if ord(c) > 127 else 7.5 for c in name) + 8
        clear = lambda lx, ty: not any(lx < cx + cw and cx < lx + nw and ty < cy + ch and cy < ty + 20 for cx, cy, cw, ch in corners)
        spots = [(x - nw / 2, y + r + 2), (x - nw / 2, y - r - 22), (x + r + 4, y - 10), (x - r - 4 - nw, y - 10)]
        spots = [(lx, ty) for lx, ty in spots if roof <= ty and ty + 22 <= floor and gx <= lx and lx + nw <= gx + gw]
        lx, ny = next((sp for sp in spots if clear(*sp)), spots[0] if spots else (x - nw / 2, y + r + 2))
        corners.append((lx, ny, nw, 20))  # later names keep off this one too
        out.append(_text(lx, ny, nw, 20, f'{name}', 13, INK, True, 'center'))
    out.append(_step(len(units) + 1))
    mix = '매출 비중: ' + ' · '.join(f'{q} {share[q]:.0%}' for q in ('스타', '캐시카우', '물음표', '개') if count[q])
    warn = ('⚠ ' + ' · '.join(checks)) if checks else ''
    moved = '작은 원과 점선: 이전 위치에서 이동' if any(u[4] for u in units) else ''
    html = ('   '.join(x for x in (escape(mix), f'<span style="color:#8A5300">{escape(warn)}</span>' if warn else '',
                                   f'<span style="color:{MUTED};font-weight:400">{moved}</span>' if moved else '') if x))
    out.append(_wrap(gx, top + height - foot + 2, gw, foot - 2, '   '.join(x for x in (mix, warn, moved) if x),
                     (14, 13, 12, 11, 10), _mix(accent, INK, 0.25), True, 'left', html))  # one line, or two when narrow
    return '\n'.join(out)


def _ansoff(items, left, top, width, height, accent):
    """Ansoff: existing/new products across, existing/new markets down; risk rises toward diversification. Items in
    the order 시장 침투, 제품 개발, 시장 개발, 다각화 ("제목|전략; 전략"). "(40%)" in a title is the share of the growth
    budget: each cell gets a bar, the shares should add up to 100%, and more than 30% on diversification is flagged."""
    if len(items) != 4:
        raise ValueError('ansoff는 4개(시장 침투, 제품 개발, 시장 개발, 다각화) 항목입니다.')
    side, head, gap = 90, 34, 10
    cw, rh = (width - side - gap) / 2, (height - head - gap - 26) / 2
    names = [('시장 침투', 'Market penetration', 0.06, '위험 낮음'), ('제품 개발', 'Product development', 0.16, '위험 중간'),
             ('시장 개발', 'Market development', 0.16, '위험 중간'), ('다각화', 'Diversification', 0.3, '위험 높음')]
    cells = []
    for item in items:
        title, lines = _parse(item)
        title, part = _share(title)  # "제품 개발* (25%)": the share first, then the focus mark
        title, hot = _focus(title)
        cells.append((title, hot, part, lines))
    parts = [c[2] for c in cells]
    given = [p for p in parts if p is not None]
    total = sum(given)
    checks = ([f'배분 합 {total * 100:g}%'] if given and abs(total - 1) > 0.01 else []) \
        + ([f'다각화 {parts[3] * 100:g}%: 위험 큼'] if parts[3] is not None and parts[3] > 0.3 else [])
    out = [f'<!-- framework ansoff{": allocation " + "/".join(f"{(p or 0) * 100:g}" for p in parts) if given else ""}'
           f'{"; check: " + "; ".join(checks) if checks else ""} -->']
    for c, label in enumerate(('기존 제품', '신제품')):
        out.append(_text(left + side + c * (cw + gap), top, cw, head - 6, label, 15, INK, True, 'center'))
    for r, label in enumerate(('기존 시장', '신시장')):
        out.append(_box(left, top + head + r * (rh + gap), side - 10, rh, '#EEF1F4', 8))
        out.append(_text(left, top + head + r * (rh + gap), side - 10, rh, label, 15, INK, True, 'center'))
    for n, ((title, hot, part, lines), (ko, en, tint, risk)) in enumerate(zip(cells, names)):
        out.append(_step(n + 1))
        x, y = left + side + (n % 2) * (cw + gap), top + head + (n // 2) * (rh + gap)
        out.append(_box(x, y, cw, rh, _mix('#FFFFFF', accent, tint), 10, f';border:3px solid {accent}' if hot else ''))
        out.append(_text(x + 16, y + 12, cw - 200, 28, title or ko, 18, INK, True))
        out.append(_text(x + cw - 190, y + 10, 174, 18, en, 11, '#3D4752', False, 'right'))
        out.append(_text(x + cw - 190, y + 28, 174, 18, risk, 11, INK if n == 3 else '#3D4752', n == 3, 'right'))
        foot = 34 if given else 0
        out.append(_bullets(x + 16, y + 50, cw - 32, rh - 60 - foot, lines, sizes=(17, 16, 15, 14, 13, 12)))
        if given:
            out.append(_box(x + 16, y + rh - 22, cw - 132, 8, '#FFFFFF', 4))
            out.append(_box(x + 16, y + rh - 22, max(8, (cw - 132) * (part or 0)), 8, accent if n < 3 else '#B3261E', 4))
            out.append(_text(x + cw - 108, y + rh - 30, 92, 22, f'배분 {(part or 0) * 100:g}%', 13, INK, True, 'right'))
    note = (f'성장 투자 배분 합 {total * 100:g}%' if given else '위험: 시장 침투 < 제품·시장 개발 < 다각화')
    out.append(_text(left + side, top + height - 20, width - side, 20, ('⚠ ' + ' · '.join(checks)) if checks else note, 13,
                     '#8A5300' if checks else MUTED, bool(checks), 'right'))
    return '\n'.join(out)


def _valuechain(items, left, top, width, height, accent):
    """Porter's value chain: 4 support activities across, 5 primary activities below, the margin at the right.
    "(12%)" in an activity's title is its share of cost: support rows and primary columns show it, the largest is
    marked, and the margin arrow says what is left (100% − costs); costs over 100% are reported."""
    if len(items) != 9:
        raise ValueError('valuechain은 9개: 지원 활동 4(기업 인프라, 인적 자원, 기술 개발, 조달) + 본원 활동 5'
                         '(구매 물류, 운영, 출하 물류, 마케팅·판매, 서비스)입니다.')
    support = ['기업 인프라', '인적 자원 관리', '기술 개발', '조달']
    primary = ['구매 물류', '운영', '출하 물류', '마케팅·판매', '서비스']
    acts = []
    for name, item in zip(support + primary, items):
        title, lines = _parse(item)
        title, cost = _share(title)
        title, hot = _focus(title)
        acts.append((title or name, hot, cost, lines))
    costs = [a[2] for a in acts if a[2] is not None]
    spent = sum(costs)
    big = max(range(9), key=lambda i: acts[i][2] or -1) if costs else None
    margin_left = 1 - spent if costs else None
    check = f'; check: 원가 합 {spent * 100:g}%' if costs and spent > 1.0001 else ''
    out = [f'<!-- framework valuechain{f": cost {spent * 100:g}%, margin {margin_left * 100:g}%; largest {acts[big][0]}" if costs else ""}'
           f'{check} -->']
    margin, gap = width * 0.1, 6
    body = width - margin - gap
    srh = height * 0.46 / 4
    for n, (title, hot, cost, lines) in enumerate(acts[:4]):
        out.append(_step(n + 1))
        y = top + n * srh
        out.append(_box(left, y + 2, body, srh - 4, '#F3F5F7', 6, f';border:2px solid {accent}' if hot else ''))
        out.append(_text(left + 12, y + 2, body * 0.2, srh - 4, title, 14, INK, True))
        out.append(_bullets(left + body * 0.22, y + 8, body * (0.62 if costs else 0.76), srh - 14, ['; '.join(lines)] if lines else [],
                            sizes=(14, 13, 12, 11)))
        if cost is not None:
            out.append(_text(left + body * 0.86, y + 2, body * 0.13, srh - 4, f'원가 {cost * 100:g}%' + (' · 최대' if n == big else ''),
                             13, '#B3261E' if n == big else MUTED, True, 'right'))
    py = top + 4 * srh + 8
    ph = height - 4 * srh - 8
    pw = (body - gap * 4) / 5
    for n, (title, hot, cost, lines) in enumerate(acts[4:]):
        out.append(_step(n + 5))
        x = left + n * (pw + gap)
        out.append(_box(x, py, pw, ph, _mix('#FFFFFF', accent, 0.1 + 0.04 * n), 6, f';border:2.5px solid {accent}' if hot else ''))
        out.append(_text(x + 10, py + 10, pw - 20, 26, title, 15, INK, True, 'center'))
        foot = 34 if costs else 0
        out.append(_bullets(x + 10, py + 44, pw - 20, ph - 52 - foot, lines, sizes=(14, 13, 12, 11)))
        if cost is not None:
            out.append(_box(x + 10, py + ph - 16, pw - 20, 6, '#FFFFFF', 3))
            out.append(_box(x + 10, py + ph - 16, max(6, (pw - 20) * min(1, cost / max(costs))), 6,
                            '#B3261E' if n + 4 == big else accent, 3))
            out.append(_text(x + 10, py + ph - 38, pw - 20, 20, f'원가 {cost * 100:g}%' + (' · 최대' if n + 4 == big else ''), 12,
                             '#9A1F17' if n + 4 == big else '#3D4752', True, 'center'))  # readable on the deepest tint
    out.append(f'<div data-pptx="shape" data-shape="arrow-right" style="position:absolute;left:{left + body + gap:.0f}px;'
               f'top:{top:.0f}px;width:{margin:.0f}px;height:{height:.0f}px;background:{accent};--tip:{margin * 0.55:.0f}px"></div>')
    out.append(_text(left + body + gap + 4, top + height / 2 - (26 if costs else 14), margin * 0.55, 28, '마진', 16, _ink(accent), True, 'center'))
    if costs:
        out.append(_text(left + body + gap + 4, top + height / 2 + 2, margin * 0.55, 28, f'{margin_left * 100:g}%', 18,
                         '#FFB4AB' if margin_left < 0 else _ink(accent), True, 'center'))
    out.append(_text(left, top - 22, body, 20, '지원 활동', 12, MUTED, True))
    out.append(_text(left, py + ph + 4, body, 20, '본원 활동' + (f' · 원가 합 {spent * 100:g}%' if costs else ''), 12,
                     '#B3261E' if check else MUTED, True))
    return '\n'.join(out)


def _fishbone(items, left, top, width, height, accent):
    """Ishikawa: the problem at the head (right), categories on bones above and below the spine with their causes.
    First item: the problem; then "범주|원인; 원인" (사람·방법·설비·재료·측정·환경 are common). Each category shows how
    many causes it holds; a cause ending in * is a root cause, listed under the head as 핵심 원인."""
    if len(items) < 3:
        raise ValueError('fishbone은 문제 하나와 원인 범주 둘 이상("범주|원인; 원인")입니다.')
    problem, cats = str(items[0]), [_parse(i) for i in items[1:]]
    roots = [(title or f'범주 {n + 1}', line[:-1].strip()) for n, (title, lines) in enumerate(cats) for line in lines
             if line.endswith('*') and not line.endswith('\\*')]
    head_w = width * 0.2
    spine_y = top + height / 2
    x0, x1 = left, left + width - head_w - 10
    out = [f'<!-- framework fishbone{": root " + ", ".join(c for _, c in roots) if roots else ""} -->']
    out.append(f'<div data-pptx="shape" data-shape="arrow-right" style="position:absolute;left:{x1:.0f}px;top:{spine_y - 60:.0f}px;'
               f'width:{head_w + 10:.0f}px;height:120px;background:{accent};--tip:36px"></div>')
    out.append(_text(x1 + 10, spine_y - 50, head_w - 40, 100, problem, 17, _ink(accent), True, 'center'))
    path = f'M0 3 L{x1 - x0:.0f} 3'
    out.append(f'<i data-pptx="vector" aria-label="척추" style="position:absolute;left:{x0:.0f}px;top:{spine_y - 3:.0f}px;'
               f'width:{x1 - x0:.0f}px;height:6px;display:block;color:{INK}"><svg viewBox="0 0 {x1 - x0:.0f} 6" width="100%" '
               f'height="100%" style="display:block"><path d="{path}" fill="none" stroke="currentColor" stroke-width="3"/></svg></i>')
    per_side = math.ceil(len(cats) / 2)
    step = (x1 - x0) / per_side
    for n, (title, lines) in enumerate(cats):
        out.append(_step(n + 1))
        up = n % 2 == 0
        k = n // 2
        bx = x0 + step * (k + 0.85)  # where the bone meets the spine
        reach = height / 2 - 34
        tx = bx - reach * 0.45
        ty = top + 4 if up else top + height - 30
        dy = (spine_y - (ty + 26)) if up else (ty - spine_y)
        bone = f'M{reach * 0.45:.1f} {dy:.1f} L0 0' if up else f'M{reach * 0.45:.1f} 0 L0 {dy:.1f}'
        box_y = (ty + 26) if up else spine_y
        hot = any(t == (title or f'범주 {n + 1}') for t, _ in roots)
        out.append(f'<i data-pptx="vector" aria-label="{escape(title or "")}" style="position:absolute;left:{tx:.0f}px;top:{box_y:.0f}px;'
                   f'width:{reach * 0.45:.0f}px;height:{max(dy, 1):.0f}px;display:block;color:{"#B3261E" if hot else "#7A848E"}"><svg '
                   f'viewBox="0 0 {reach * 0.45:.1f} {max(dy, 1):.1f}" width="100%" height="100%" style="display:block"><path d="{bone}" '
                   f'fill="none" stroke="currentColor" stroke-width="{3 if hot else 2}"/></svg></i>')
        out.append(_box(tx - 70, ty, 150, 26, _mix('#FFFFFF', accent, 0.16), 13, ';border:2px solid #B3261E' if hot else ''))
        out.append(_text(tx - 70, ty, 150, 26, f'{title or f"범주 {n + 1}"} ({len(lines)})', 14, INK, True, 'center'))
        ly = (ty + 34) if up else (spine_y + 12)
        hi = tx - 8  # causes sit left of their own bone, clear of the previous bone on the same side
        lo = x0 + 4 if k == 0 else tx - step + reach * 0.45 + 10
        need = max((sum(13 if ord(ch) > 127 else 7.5 for ch in line.rstrip('*')) + 22 for line in lines), default=0)
        bl = max(lo, hi - need)
        out.append(_bullets(bl, ly, hi - bl, (spine_y - 10 - ly) if up else (ty - 8 - ly), lines, MUTED, sizes=(13, 12, 11)))
    if roots:  # under the head: what the team agreed to fix first
        out.append(_step(len(cats) + 1))
        y = spine_y + 76
        out.append(_text(x1 + 10, y, head_w, 22, '핵심 원인', 14, '#B3261E', True))
        body = '\n'.join(f'{t}: {c}' for t, c in roots)
        html = '<br>'.join(f'<b>{escape(t)}</b> {escape(c)}' for t, c in roots)
        out.append(_wrap(x1 + 10, y + 26, head_w, top + height - y - 30, body, (14, 13, 12), INK, False, 'left', html))
    return '\n'.join(out)


# ---------- positioning map, stakeholder map, 7S, persona, empathy map, gap analysis, Minto pyramid ----------

def _dot(x, y, r, fill, extra=''):
    return _box(x - r, y - r, 2 * r, 2 * r, fill, r, extra)


def _positioning(items, left, top, width, height, accent):
    """First item: the axes "왼쪽|오른쪽|아래|위[|원 크기의 뜻]"; then "이름|x|y[|크기][|x,y]" on -5..5 (scores on 0..10
    are read with 5 as the centre). A name ending in * is us; "x,y" after our point marks where we want to be. With
    sizes (매출, 점유율) the dots become bubbles whose area follows the size, and the legend says what the size means.
    Names go right of their dot, or left, above or below when that spot is taken."""
    axes = [a.strip() for a in str(items[0]).split('|')]
    if len(axes) not in (4, 5) or len(items) < 3:
        raise ValueError('positioning은 첫 항목 "왼쪽|오른쪽|아래|위[|원 크기의 뜻]" 다음 "이름|x(-5~5)|y(-5~5)[|크기]"를 둘 이상 줍니다.')
    brands = []
    for item in items[1:]:
        p = [x.strip() for x in str(item).split('|')] + ['', '', '']
        try:
            x, y = float(p[1]), float(p[2])
        except ValueError:
            raise ValueError(f'좌표는 -5~5(또는 0~10) 숫자입니다: {item}')
        target, size = None, None
        for extra in p[3:]:
            if ',' in extra and re.fullmatch(r'\s*-?[\d.]+\s*,\s*-?[\d.]+\s*', extra):
                target = tuple(float(v) for v in extra.split(','))
            elif extra:
                size = _amount(extra)
        brands.append([p[0].rstrip('*').strip(), p[0].endswith('*'), x, y, size, target])
    coords = [v for b in brands for v in (b[2], b[3], *(b[5] or ()))]
    tens = all(0 <= v <= 10 for v in coords) and any(v > 5 for v in coords)  # a 0~10 score sheet
    if tens:
        for b in brands:
            b[2], b[3] = b[2] - 5, b[3] - 5
            b[5] = (b[5][0] - 5, b[5][1] - 5) if b[5] else None
    biggest = max((b[4] for b in brands if b[4]), default=None)
    radius = lambda b: (8 + 30 * math.sqrt(max(b[4], 0) / biggest)) if biggest and b[4] else (13 if b[1] else 9)
    side = min(height - 40, width * 0.62, width - 240)  # room for the axis names either side, whatever the height
    gx, gy = left + (width - side) / 2, top + 10
    cx, cy = gx + side / 2, gy + side / 2
    aw = min(160, (width - side) / 2 - 12)  # axis names stay inside the area
    px = lambda v: cx + max(-5.0, min(5.0, v)) / 5 * (side / 2 - 30)
    py = lambda v: cy - max(-5.0, min(5.0, v)) / 5 * (side / 2 - 30)
    meaning = axes[4].split('=')[-1].strip() if len(axes) == 5 else '크기'
    out = [f'<!-- framework positioning{": scale 0-10" if tens else ""} -->', _box(gx, gy, side, side, '#F7F8FA', 8),
           _box(gx + 10, cy, side - 20, 1.5, '#9AA3AD'), _box(cx, gy + 10, 1.5, side - 20, '#9AA3AD'),
           _text(gx - 10 - aw, cy - 12, aw, 24, axes[0], 14, INK, True, 'right'), _text(gx + side + 10, cy - 12, aw, 24, axes[1], 14, INK, True),
           _text(cx - 150, gy + side + 6, 300, 24, axes[2], 14, INK, True, 'center'), _text(cx - 150, gy - 26, 300, 22, axes[3], 14, INK, True, 'center')]
    if biggest:
        out.append(_wrap(gx + side + 10, gy + side - 40, aw, 40, f'원 넓이 = {meaning}', (12, 11), MUTED))
    hit = lambda a, b: a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]
    taken = [(px(b[2]) - radius(b), py(b[3]) - radius(b), 2 * radius(b), 2 * radius(b)) for b in brands]
    taken += [(gx + 10, cy - 2, side - 20, 5), (cx - 2, gy + 10, 5, side - 20)]  # names keep off the two axes
    labels = []  # (key, width, height, options in order of preference); fixed obstacles stay in `taken`
    for k, b in enumerate(brands):  # our target ring and the dashed path to it
        if b[1] and b[5]:
            bx, by = px(b[5][0]), py(b[5][1])
            taken.append((bx - 16, by - 16, 32, 32))
            ax, ay = px(b[2]), py(b[3])
            taken += [(ax + (bx - ax) * t / 8 - 3, ay + (by - ay) * t / 8 - 3, 6, 6) for t in range(1, 8)]
            labels.append((('goal', k), 64, 20, [(bx - 32, by + 18), (bx - 32, by - 40), (bx + 20, by - 10), (bx - 84, by - 10)]))
    for k, b in sorted(enumerate(brands), key=lambda kb: -kb[1][1]):  # our name first, then the rest by input order
        name, us, x, y = b[:4]
        r, size = radius(b), 15 if us else 13
        w, h = sum(size * (0.6 if ord(ch) < 128 else 1.0) for ch in name) + 6, size + 9
        X, Y = px(x), py(y)
        labels.append((('name', k), w, h,
                       [(X - w / 2, Y - r - h - 2), (X - w / 2, Y + r + 2), (X + r + 4, Y - h / 2), (X - r - 4 - w, Y - h / 2)] if us else
                       [(X + r + 4, Y - h / 2), (X - r - 4 - w, Y - h / 2), (X - w / 2, Y - r - h - 2), (X - w / 2, Y + r + 2)]))
    dots = {k: taken[k] for k in range(len(brands))}
    placed = {}
    def good(key, o, w, h, skip=None):  # inside the plot and clear of every dot, line and other name
        own = dots.get(key[1]) if key[0] == 'name' else None
        rect = (*o, w, h)
        return (gx + 4 <= o[0] and o[0] + w <= gx + side - 4 and gy + 4 <= o[1] and o[1] + h <= gy + side - 4
                and not any(hit(rect, t) for t in taken if t is not own)
                and not any(hit(rect, v) for kk, v in placed.items() if kk not in (key, skip)))
    for key, w, h, options in labels:
        pick = next((o for o in options if good(key, o, w, h)), None)
        if pick is None:  # move one name placed earlier to another good spot if that frees one here
            for other, ow, oh, oopts in labels:
                if other not in placed or pick:
                    continue
                for alt in oopts:
                    if alt == placed[other][:2] or not good(other, alt, ow, oh, skip=other):
                        continue
                    keep = placed[other]
                    placed[other] = (*alt, ow, oh)
                    pick = next((o for o in options if good(key, o, w, h)), None)
                    if pick:
                        break
                    placed[other] = keep
        placed[key] = (*(pick or options[0]), w, h)
    goal = {k: v[:2] for (kind, k), v in placed.items() if kind == 'goal'}
    spots = {k: v for (kind, k), v in placed.items() if kind == 'name'}
    for n, (k, b) in enumerate(sorted(enumerate(brands), key=lambda kb: -(kb[1][4] or 0)), 1):  # big bubbles first
        name, us, x, y, size, target = b
        out.append(_step(n))
        r = radius(b)
        if us and target:  # where we want to go: a ring and a dashed line from today
            bx, by = px(target[0]), py(target[1])
            out.append(_segment(px(x), py(y), bx, by, accent, '목표 이동', True, 2.5))
            out.append(_dot(bx, by, 16, '#FFFFFF', f';border:2.5px solid {accent}'))
            out.append(_text(*goal[k], 64, 20, '목표 위치', 12, accent, True, 'center'))
        fill = accent if us else ('#8C96A1' if not biggest else _mix('#FFFFFF', '#5B6670', 0.55))
        out.append(_dot(px(x), py(y), r, fill, ';border:2px solid #FFFFFF'))
        lx, ly, w, h = spots[k]
        out.append(_text(lx, ly, w, h, name, 15 if us else 13, accent if us else INK, True, 'center'))
    return '\n'.join(out)


def _stakeholder(items, left, top, width, height, accent):
    """Power x interest: "이름|영향력 1-10|관심도 1-10[|태도 +·0·-][|관리 방안]"; the quadrant says how to handle each one.
    Attitudes colour the dots (지지 green, 중립 grey, 반대 red) and a powerful opponent is flagged; with notes, the
    map narrows and a list on the right gives each stakeholder's plan, most demanding quadrant first."""
    people = []
    for item in items:
        p = [x.strip() for x in str(item).split('|')] + ['', '', '']
        try:
            power, interest = float(p[1]), float(p[2])
        except ValueError:
            raise ValueError(f'stakeholder 항목은 "이름|영향력(1-10)|관심도(1-10)[|태도 +·0·-][|관리 방안]"입니다: {item}')
        mood = ATTITUDE.get(p[3]) if p[3] in ATTITUDE else None
        note = p[4] if mood or not p[3] else p[3]  # "이름|9|8|월 1회 보고" also works
        people.append((p[0], power, interest, mood, note))
    quad = lambda pw, it: (1 if it > 5.5 else 0) + (0 if pw > 5.5 else 2)  # 0 만족 유지, 1 집중 관리, 2 모니터링, 3 정보 공유
    risky = [n for n, pw, it, mood, _ in people if pw > 5.5 and mood and mood[0] == '반대']
    notes = any(n for *_, n in people)
    axis = 36
    mw = width * 0.56 if notes else width
    gx, gy, gw, gh = left + axis + 10, top, mw - axis - 10, height - 30 - (22 if risky else 0)
    out = [f'<!-- framework stakeholder{": check 영향력 큰 반대 " + ", ".join(risky) if risky else ""} -->']
    quads = [(0, 0, '만족 유지', 'Keep satisfied', 0.08), (1, 0, '집중 관리', 'Manage closely', 0.2),
             (0, 1, '모니터링', 'Monitor', 0.03), (1, 1, '정보 공유', 'Keep informed', 0.1)]
    for c, r, ko, en, tint in quads:
        x, y = gx + c * gw / 2, gy + r * gh / 2
        out.append(_box(x + 3, y + 3, gw / 2 - 6, gh / 2 - 6, _mix('#FFFFFF', accent, tint), 8))
        out.append(_text(x + 16, y + (10 if r == 0 else gh / 2 - 36), gw / 2 - 30, 24, f'{ko} · {en}' if gw > 700 else ko, 13,
                         _mix(accent, INK, 0.3), True))
    out.append(_text(gx, gy + gh + 4, gw, 22, '관심도 →', 13, INK, True, 'center'))
    out.append(_vertical(left, gy, axis, gh, '영향력↑'))
    if any(m for *_, m, _ in people):
        legend = ' '.join(f'<span style="color:{c}">●</span> {k}' for k, c in (('지지', '#17734A'), ('중립', '#6B7684'), ('반대', '#B3261E')))
        out.append(f'<p data-pptx="text" style="position:absolute;margin:0;left:{gx + gw - 200:.0f}px;top:{gy + gh + 5:.0f}px;width:200px;'
                   f'height:18px;font-size:12px;line-height:18px;color:{MUTED};text-align:right">{legend}</p>')
    if risky:
        out.append(_text(gx, gy + gh + 28, gw, 20, f'⚠ 영향력 큰 반대: {", ".join(risky)} → 개별 설득 계획 필요', 13, '#B3261E', True))
    order = sorted(range(len(people)), key=lambda k: ([1, 0, 3, 2].index(quad(people[k][1], people[k][2])), -people[k][1]))
    for n, k in enumerate(order if notes else range(len(people)), 1):
        name, power, interest, mood, _ = people[k]
        out.append(_step(n))
        x = gx + 20 + (min(10, max(1, interest)) - 1) / 9 * (gw - 40)
        y = gy + 20 + (1 - (min(10, max(1, power)) - 1) / 9) * (gh - 40)
        out.append(_dot(x, y, 9, mood[1] if mood else INK, ';border:2px solid #FFFFFF'))
        out.append(_text(x + 12, y - 11, 150, 22, name, 13, INK, True))
    if notes:
        lx = left + mw + 24
        lw = left + width - lx
        rh = min(62, height / len(people))
        for n, k in enumerate(order, 1):
            name, power, interest, mood, note = people[k]
            out.append(_step(n))
            y = top + (n - 1) * rh
            out.append(_dot(lx + 8, y + 14, 6, mood[1] if mood else INK))
            out.append(_text(lx + 22, y + 2, lw - 130, 24, name, 15, INK, True))
            out.append(_text(lx + lw - 110, y + 2, 110, 24, ['만족 유지', '집중 관리', '모니터링', '정보 공유'][quad(power, interest)],
                             12, _mix(accent, INK, 0.3), True, 'right'))
            if note:
                out.append(_wrap(lx + 22, y + 26, lw - 22, rh - 30, note, (13, 12), MUTED))
    return '\n'.join(out)


def _7s(items, left, top, width, height, accent):
    """McKinsey 7S: shared values in the middle, strategy, structure, systems (hard) and style, staff, skills (soft)
    around it, every element linked. Items in that order, each "이름|짧은 설명" or just the note. A title or note
    ending in "!" marks an element out of line with the rest: a red ring, red links to the centre and to strategy,
    and a line under the wheel naming what to realign."""
    if len(items) != 7:
        raise ValueError('7s는 7개(공유 가치, 전략, 구조, 시스템, 스타일, 인력, 기술)입니다.')
    names = ['공유 가치', '전략', '구조', '시스템', '스타일', '인력', '기술']
    hard = {1, 2, 3}
    parsed = []
    for k, item in enumerate(items):
        title, notes = _parse(item)
        off = bool(title and title.endswith('!')) or bool(notes and notes[-1].endswith('!'))
        title = (title or names[k]).rstrip('!').strip()
        notes = [n.rstrip('!').strip() for n in notes]
        parsed.append((title, notes, off))
    bad = [p[0] for p in parsed if p[2]]
    cx, cy = left + width / 2, top + height / 2
    d = min(height * 0.3, width * 0.16)
    R = min(height / 2 - d / 2 - 4, width / 2 - d / 2 - 4)
    spots = [(cx, cy)] + [(cx + R * math.cos(math.radians(-90 + 60 * k)), cy + R * math.sin(math.radians(-90 + 60 * k))) for k in range(6)]
    x0, y0 = left, top
    pairs = [(i, j) for i in range(7) for j in range(i + 1, 7)]
    red = {(i, j) for i, j in pairs if (parsed[i][2] or parsed[j][2]) and {i, j} & {0, 1} and i != j}
    path = lambda ps: ''.join(f'M{spots[i][0] - x0:.1f} {spots[i][1] - y0:.1f} L{spots[j][0] - x0:.1f} {spots[j][1] - y0:.1f}' for i, j in ps)
    vec = lambda ps, color, w, label: (f'<i data-pptx="vector" aria-label="{label}" style="position:absolute;left:{x0:.0f}px;top:{y0:.0f}px;'
                                       f'width:{width:.0f}px;height:{height:.0f}px;display:block;color:{color}"><svg viewBox="0 0 {width:.1f} '
                                       f'{height:.1f}" width="100%" height="100%" style="display:block"><path d="{path(ps)}" fill="none" '
                                       f'stroke="currentColor" stroke-width="{w}"/></svg></i>')
    out = [f'<!-- framework 7s{": check 정렬 안 됨 " + ", ".join(bad) if bad else ""} -->',
           vec([p for p in pairs if p not in red], '#C9D1D9', 1.5, '7S 연결')]
    if red:
        out.append(vec(sorted(red), '#E0A39E', 2.5, '정렬 안 된 연결'))
    for k, ((x, y), (title, notes, off)) in enumerate(zip(spots, parsed)):
        out.append(_step(k + 1))
        fill = accent if k == 0 else _mix('#FFFFFF', accent, 0.32 if k in hard else 0.12)
        ink = _ink(fill)
        out.append(_dot(x, y, d / 2, fill, ';border:3px solid ' + ('#B3261E' if off else '#FFFFFF')))
        out.append(_text(x - d / 2 + 8, y - d * 0.22, d - 16, 24, title + (' ⚠' if off else ''), 16, ink, True, 'center'))
        note = '; '.join(notes)
        if note:
            size = 12
            per = max(4, int((d * 0.78) / (size * 0.95)))
            rows = min(3, math.ceil(len(note) / per))
            out.append(f'<p data-pptx="text" style="position:absolute;margin:0;left:{x - d * 0.39:.0f}px;top:{y + 2:.0f}px;'
                       f'width:{d * 0.78:.0f}px;height:{rows * 16}px;font-size:{size}px;line-height:16px;color:{ink};text-align:center">'
                       f'{escape(note[:per * 3])}</p>')
    out.append(_text(left, top + height - 20, width, 20, '진한 원: 하드 요소(전략·구조·시스템) · 옅은 원: 소프트 요소', 12, MUTED, False, 'right'))
    if bad:  # the top-left corner stays clear of the wheel
        out.append(_step(8))
        out.append(_wrap(left, top, min(width / 2 - R - d / 2 - 16, 300), 90, f'⚠ 정렬 안 됨: {", ".join(bad)}\n공유 가치·전략에 맞춰 '
                         '손볼 요소입니다', (15, 14, 13, 12), '#B3261E', True))
    return '\n'.join(out)


def _persona(items, left, top, width, height, accent):
    """First item "이름|나이·직업|한마디"; then up to four blocks "목표|…", "불편|…", "행동|…", "채널|…". Items
    "왼쪽 끝|오른쪽 끝|0-100" are trait sliders (가격 민감|품질 중시|70) and share one block, 성향."""
    head = [p.strip() for p in str(items[0]).split('|')] + ['', '']
    sliders, blocks = [], []
    for item in items[1:]:
        p = [x.strip() for x in str(item).split('|')]
        if len(p) == 3 and re.fullmatch(r'-?\d+(\.\d+)?%?', p[2]):
            sliders.append((p[0], p[1], max(0.0, min(100.0, float(p[2].rstrip('%'))))))
        else:
            blocks.append(item)
    if not blocks and not sliders:
        raise ValueError('persona는 "이름|나이·직업|한마디" 다음 "목표|…" 같은 칸이나 "왼쪽|오른쪽|0-100" 성향을 하나 이상 줍니다.')
    blocks = blocks[:4]
    lw = width * 0.3
    out = [f'<!-- framework persona{f": {len(sliders)} traits" if sliders else ""} -->',
           _box(left, top, lw, height, _mix('#FFFFFF', accent, 0.1), 12)]
    d = min(120, lw * 0.5)
    out.append(_dot(left + lw / 2, top + 30 + d / 2, d / 2, accent))
    out.append(_text(left + lw / 2 - d / 2, top + 30, d, d, head[0][:1], 44, _ink(accent), True, 'center'))
    out.append(_text(left + 16, top + 44 + d, lw - 32, 34, head[0], 24, INK, True, 'center'))
    out.append(_text(left + 16, top + 80 + d, lw - 32, 24, head[1], 15, MUTED, False, 'center'))
    if head[2]:
        out.append(_box(left + 20, top + 120 + d, lw - 40, 1, '#C9D1D9'))
        out.append(_wrap(left + 24, top + 136 + d, lw - 48, height - 150 - d, f'“{head[2]}”', (17, 16, 15, 14), INK, False, 'center'))
    gx, gw, gap = left + lw + 16, width - lw - 16, 14
    cells = len(blocks) + (1 if sliders else 0)
    cols = 2 if cells > 1 else 1
    rows = math.ceil(cells / cols)
    bw, bh = (gw - gap * (cols - 1)) / cols, (height - gap * (rows - 1)) / rows
    icons = {'목표': 'target', '불편': 'frown', '고충': 'frown', '행동': 'footprints', '채널': 'smartphone', '니즈': 'heart'}
    for n, item in enumerate(blocks):
        out.append(_step(n + 2))
        title, lines = _parse(item)
        title = title or ['목표', '불편', '행동', '채널'][n]
        x, y = gx + (n % cols) * (bw + gap), top + (n // cols) * (bh + gap)
        out.append(_block(x, y, bw, bh, title, lines, accent, '#F3F5F7', icon=icons.get(title.rstrip('*'), 'circle-dot')))
    if sliders:  # traits: where this person sits between two ends
        n = len(blocks)
        out.append(_step(n + 2))
        x, y = gx + (n % cols) * (bw + gap), top + (n // cols) * (bh + gap)
        if cols == 2 and n % 2 == 0:  # alone on the last row: the whole width, sliders side by side
            bw = gw
        out.append(_box(x, y, bw, bh, '#F3F5F7', 10))
        out.append(_icon(x + 16, y + 17, 26, 'sliders-horizontal', accent))
        out.append(_text(x + 52, y + 14, bw - 64, 34, '성향', 17, INK, True))
        across = 2 if bw > 600 and len(sliders) > 1 else 1
        per = math.ceil(len(sliders) / across)
        rh = min(52, (bh - 70) / per)
        sw = (bw - 32 - 40 * (across - 1)) / across
        for k, (a, b, v) in enumerate(sliders):
            sx, sy = x + 16 + (k // per) * (sw + 40), y + 62 + (k % per) * rh
            out.append(_text(sx, sy, sw / 2, 20, a, 13, INK if v < 50 else MUTED, v < 50))
            out.append(_text(sx + sw / 2, sy, sw / 2, 20, b, 13, INK if v > 50 else MUTED, v > 50, 'right'))
            ty = sy + 28
            out.append(_box(sx, ty, sw, 4, '#D5DBE1', 2))
            out.append(_dot(sx + sw * v / 100, ty + 2, 8, accent, ';border:2px solid #FFFFFF'))
    return '\n'.join(out)


def _empathy(items, left, top, width, height, accent):
    """Empathy map: 생각·감정, 보는 것, 듣는 것, 말·행동 around the person; 고충 and 얻는 것 below. Six items
    (a seventh names the person)."""
    if len(items) not in (6, 7):
        raise ValueError('empathy는 6개(생각·감정, 보는 것, 듣는 것, 말·행동, 고충, 얻는 것)와 선택으로 이름입니다.')
    names = [('생각·감정', 'Think & feel'), ('보는 것', 'See'), ('듣는 것', 'Hear'), ('말·행동', 'Say & do'),
             ('고충', 'Pains'), ('얻는 것', 'Gains')]
    who = str(items[6]) if len(items) == 7 else '고객'
    gap, bottom = 12, height * 0.27
    top_h = height - bottom - gap
    bw, bh = (width - gap) / 2, (top_h - gap) / 2
    out = ['<!-- framework empathy -->']
    d = min(96, bh * 0.66)
    for n in range(4):
        out.append(_step(n + 1))
        title, lines = _parse(items[n])
        x, y = left + (n % 2) * (bw + gap), top + (n // 2) * (bh + gap)
        # the person sits on the inner corners: the lower right card starts its title past the circle
        out.append(_block(x, y, bw, bh, title or names[n][0], lines, accent, '#F3F5F7', inset=d / 2 + 4 if n == 3 else 0))
    cx, cy = left + width / 2, top + top_h / 2
    out.append(_dot(cx, cy, d / 2, accent, ';border:5px solid #FFFFFF'))
    out.append(_icon(cx - 18, cy - d * 0.3, 36, 'user-round', _ink(accent)))
    out.append(_text(cx - d / 2 + 6, cy + 6, d - 12, 26, who, 15, _ink(accent), True, 'center'))
    for n, tint in ((4, '#FBEDEC'), (5, '#EAF5EE')):
        out.append(_step(n + 1))
        title, lines = _parse(items[n])
        x = left + (n - 4) * (bw + gap)
        out.append(_block(x, top + top_h + gap, bw, bottom, title or names[n][0], lines, accent, tint, names[n][1]))
    return '\n'.join(out)


def _gap(items, left, top, width, height, accent):
    """Gap analysis: "항목|현재|목표[|단위][|중요도]" -> a track, today's bar, the target mark, the gap and how much of
    the target is reached. "↓" after the target means lower is better (불량률|3.1|1.5↓|%). With importance (1-5),
    rows are ranked by gap × importance, the gap measured against the scale, so the first row is where to start."""
    rows = []
    for item in items:
        p = [x.strip() for x in str(item).split('|')] + ['', '', '', '']
        lower = p[2].endswith('↓')
        try:
            now, goal = float(p[1]), float(p[2].rstrip('↓ '))
        except ValueError:
            raise ValueError(f'gap 항목은 "항목|현재|목표[|단위][|중요도]"입니다(낮을수록 좋으면 목표에 ↓): {item}')
        unit, weight = '', None
        for extra in (x for x in p[3:] if x):
            try:
                weight = float(extra) if weight is None else weight
            except ValueError:
                unit = unit or extra
        rows.append((p[0], now, goal, unit, weight, lower))
    top_value = max(max(r[1], r[2]) for r in rows)
    scale = 5 if top_value <= 5 else 10 if top_value <= 10 else 100 if top_value <= 100 else top_value * 1.1
    short = lambda r: (r[1] - r[2]) if r[5] else (r[2] - r[1])  # how far from the target, in the good direction
    weighted = any(r[4] is not None for r in rows)
    rows.sort(key=lambda r: -(short(r) / scale * (r[4] if r[4] is not None else 1)) if weighted else -short(r))
    lab, tail, gap = width * 0.22, 210, 12
    tw = width - lab - tail
    rh = min(70, (height - 30 - gap * (len(rows) - 1)) / len(rows))
    first = [r[0] for r in rows if short(r) > 0][:2]
    out = [f'<!-- framework gap: {"priority" if weighted else "largest"} {", ".join(first) if first else "none"} -->',
           _text(left + lab, top, tw / 2, 22, '■ 현재', 12, MUTED, True),
           _text(left + lab + 80, top, 200, 22, '| 목표', 12, accent, True)]
    if weighted:
        out.append(_text(left + lab + 200, top, max(tw - 200, 120), 22, '순서: 차이 × 중요도', 12, MUTED, False, 'right'))
    for n, (name, now, goal, unit, weight, lower) in enumerate(rows):
        out.append(_step(n + 1))
        y = top + 30 + n * (rh + gap)
        bar = min(rh * 0.42, 26)
        by = y + (rh - bar) / 2
        out.append(_text(left, y, lab - 16, rh, name, 15, INK, True))
        diff = short((name, now, goal, unit, weight, lower))
        if n == 0 and diff > 0:
            out.append(_text(left, y + rh / 2 + 8, lab - 16, 18, '우선 개선' if weighted else '최대 차이', 11, '#B3261E', True))
        if weight is not None:
            out.append(_text(left, y + 2, lab - 16, 16, f'중요도 {weight:g}', 11, MUTED, False, 'right'))
        out.append(_box(left + lab, by, tw, bar, '#EEF1F4', bar / 2))
        out.append(_box(left + lab, by, max(bar, tw * min(now, scale) / scale), bar, '#8C96A1', bar / 2))
        gx = left + lab + tw * min(goal, scale) / scale
        out.append(_box(gx - 2, by - 8, 4, bar + 16, accent, 2))
        reach = (goal / now if now else 1.0) if lower else (now / goal if goal else 0)
        sign = '+' if goal - now > 0 else ''
        out.append(_text(left + lab + tw + 16, y + rh / 2 - 20, tail - 16, 20,
                         f'{now:g}→{goal:g}{"↓" if lower else ""}{unit} ({sign}{goal - now:g})', 13,
                         '#B3261E' if diff > 0 else '#17734A', True))
        out.append(_text(left + lab + tw + 16, y + rh / 2 + 1, tail - 16, 18, f'달성 {min(reach, 9.99):.0%}', 12, MUTED))
    out.append(_text(left + lab, top + height - 18, tw, 18, f'눈금 0~{scale:g}', 11, MUTED, False, 'right'))
    return '\n'.join(out)


def _minto(items, left, top, width, height, accent):
    """Minto pyramid top-down: the key message, its supporting points, their evidence ("핵심 > 근거 > 세부").
    "S: 상황", "C: 문제", "Q: 질문" items make the introduction on the left that leads to the answer at the top.
    A point with a single piece of support is reported (a group needs two or more)."""
    scq, paths = [], []
    for item in items:
        m = re.match(r'\s*(S|C|Q|상황|문제|과제|질문)\s*[:：]\s*(.+)', str(item), re.I)
        if m and '>' not in str(item):
            scq.append((SCQ[m.group(1).lower()], m.group(2).strip()))
        else:
            paths.append(item)
    if not paths:
        raise ValueError('minto에는 "핵심 메시지 > 근거 > 세부" 경로가 하나 이상 있어야 합니다.')
    nodes = _tree_nodes(paths, 1)
    depth = max(n['depth'] for n in nodes) + 1
    if depth > 4:
        raise ValueError('피라미드는 4단계까지입니다.')
    lone = [n['name'].rstrip('*').strip() for n in nodes if len(n['kids']) == 1]
    out = [f'<!-- framework minto: {len(nodes)} boxes, {depth} levels{"; check: 근거 하나뿐 " + ", ".join(lone) if lone else ""} -->']
    if scq:  # the introduction: situation, complication, question, then the answer at the top of the pyramid
        side = width * 0.25
        gap = 14
        bh = min(100, (height - gap * (len(scq) - 1)) / len(scq))
        for k, (label, text) in enumerate(scq):
            out.append(_step(k + 1))
            y = top + k * (bh + gap)
            out.append(_box(left, y, side, bh, '#F3F5F7', 8).replace('<div ', f'<div id="mt-scq{k}" ', 1))
            out.append(_text(left + 14, y + 10, side - 28, 22, label, 13, _mix(accent, INK, 0.25), True))
            out.append(_wrap(left + 14, y + 36, side - 28, bh - 44, text, (15, 14, 13, 12), INK))
        left, width = left + side + 48, width - side - 48
    shift = len(scq)
    leaves = [i for i, n in enumerate(nodes) if not n['kids']]
    gapy = 36
    rowh = (height - gapy * (depth - 1)) / depth
    bh = min(rowh, 72 if depth <= 3 else 56)
    slot = width / len(leaves)
    cx = {i: left + slot * (k + 0.5) for k, i in enumerate(leaves)}
    for i in sorted(range(len(nodes)), key=lambda i: -nodes[i]['depth']):
        if nodes[i]['kids']:
            cx[i] = sum(cx[c] for c in nodes[i]['kids']) / len(nodes[i]['kids'])
    for i, n in enumerate(nodes):
        out.append(_step(n['depth'] + 1 + shift))
        y = top + n['depth'] * (rowh + gapy)
        w = min(width * 0.6, slot * 2.2) if n['depth'] == 0 else min(slot - 12, 260) if not n['kids'] else min(slot * len(n['kids']) - 16, 300)
        x = cx[i] - w / 2
        name = n['name'].rstrip('*').strip()
        fill, ink = (accent, _ink(accent)) if n['depth'] == 0 else (_mix('#FFFFFF', accent, 0.14), INK) if n['kids'] else ('#FFFFFF', INK)
        border = '' if n['depth'] == 0 else ';border:1px solid #D5DBE1' if not n['name'].endswith('*') else f';border:2px solid {accent}'
        sid = f'mt-{i}'
        out.append(_box(x, y, w, bh, fill, 8, border).replace('<div ', f'<div id="{sid}" ', 1))
        size = 18 if n['depth'] == 0 else 15 if n['kids'] else 13
        per = max(4, int((w - 20) / (size * 0.95)))
        rows = max(1, min(3, math.ceil(len(name) / per)))
        lh = round(size * 1.35)
        out.append(f'<p data-pptx="text" data-in="{sid}" style="position:absolute;margin:0;left:{x + 10:.0f}px;'
                   f'top:{y + (bh - lh * rows) / 2:.0f}px;width:{w - 20:.0f}px;height:{lh * rows}px;font-size:{size}px;'
                   f'line-height:{lh}px;color:{ink};font-weight:{700 if n["kids"] else 500};text-align:center">{escape(name)}</p>')
        if n['parent'] is not None:
            mid = top + n['depth'] * (rowh + gapy) - gapy / 2
            out.append(f'<div data-pptx="connector" id="mt-a{i}" data-from="mt-{n["parent"]}" data-to="{sid}" data-from-side="bottom" '
                       f'data-to-side="top" data-mid="{mid:.1f}" data-width="1.5" data-arrow="none" style="color:#9AA3AD"></div>')
        elif scq:  # the question leads to the answer
            out.append(f'<div data-pptx="connector" id="mt-qa" data-from="mt-scq{len(scq) - 1}" data-to="{sid}" data-from-side="right" '
                       f'data-to-side="left" data-mid="{left - 24:.1f}" data-width="2" style="color:{accent}"></div>')
    return '\n'.join(out)


def items_from_file(path, kind):
    """A CSV or Excel sheet as framework items: each row joined with "|" (risk registers, RACI charts, stakeholder
    lists kept in Excel). RACI keeps the header row (the roles); a journey's headers become its row names."""
    from . import data
    df = data.load(path)
    cell = lambda v: '' if str(v).strip() in ('', 'nan', 'None') else (f'{v:g}' if isinstance(v, float) else str(v).strip())
    rows = ['|'.join(cell(v) for v in row) for row in df.itertuples(index=False)]
    cols = [str(c).strip() for c in df.columns]
    if kind in ('raci', 'decision'):  # the header row carries the roles / the criteria with their weights
        rows.insert(0, '|'.join(cols))
    elif kind == 'bsc':  # 관점, 목표, 지표, 목표값, 이어지는 목표
        rows = [r.replace('|', ' > ', 1) for r in rows]
    elif kind == 'journey' and len(cols) >= 6:
        rows.insert(0, '#' + '|'.join(cols[1:6]))
    return [r for r in rows if r.strip('|')]


_UNITS = {'조': 1e12, '억': 1e8, '만': 1e4, '천': 1e3, '%': 0.01, '%p': 0.01}


def _num(text):
    """'1,321억' -> 1.321e11, '63.7만 명' -> 637000, '7.8%' -> 0.078; None when there is no number."""
    m = re.match(r'\s*([+-]?[\d,]*\.?\d+)\s*(조|억|만|천|%p|%)?', str(text))
    if not m:
        return None
    return float(m.group(1).replace(',', '')) * _UNITS.get(m.group(2) or '', 1)


# ---------- decision matrix, balanced scorecard, roadmap, pricing tiers, golden circle, value proposition canvas ----------

def _wrap(x, y, w, h, text, sizes=(15, 14, 13, 12), color=INK, bold=False, align='left', html=None):
    """Wrapping text in the largest size whose lines fit (w, h); `html` is shown instead of the escaped text
    (spans for colour), measured by `text`. The box is as tall as its lines, starting at y."""
    size, lh, rows = _fit(text, w, h, sizes)
    body = html if html is not None else '<br>'.join(escape(p) for p in str(text).split('\n'))
    return (f'<p data-pptx="text" style="position:absolute;margin:0;left:{x:.0f}px;top:{y:.0f}px;width:{w:.0f}px;'
            f'height:{rows * lh}px;font-size:{size}px;line-height:{lh}px;color:{color};{"font-weight:700;" if bold else ""}'
            f'text-align:{align}">{body}</p>')


def _decision(items, left, top, width, height, accent):
    """Weighted decision matrix: first "대안|기준:가중치|…" (any unit; made into shares), then "대안명|점수|점수…"
    (higher is better). A criterion weighted 필수 is a knock-out: O/X per alternative, and one that fails is greyed,
    ranked 탈락 and left out of the scoring. A native table ranked by the weighted total, score cells tinted by score,
    the winner marked; under it, whether moving any one weight by ±10%p (the others scaled to keep 100%) changes the
    winner."""
    rows = [[c.strip() for c in str(i).split('|')] for i in items]
    if len(rows) < 3 or len(rows[0]) < 3 or any(len(r) != len(rows[0]) for r in rows):
        raise ValueError('decision은 "대안|기준:가중치|기준:가중치…" 다음 "대안명|점수|점수…"(대안 2개 이상)이고 '
                         '모든 행의 칸 수가 같아야 합니다.')
    crit = []  # (name, weight); None for a must-have
    for c in rows[0][1:]:
        name, _, w = c.rpartition(':')
        if w.strip().lower() in ('필수', 'must'):
            crit.append((name.strip() or c, None))
            continue
        try:
            crit.append((name.strip() or c, float(w.strip().rstrip('%'))))
        except ValueError:
            raise ValueError(f'decision 기준은 "이름:가중치"(예: 가격:30) 또는 "이름:필수"입니다: {c}')
    scored = [k for k, (_, w) in enumerate(crit) if w is not None]
    musts = [k for k, (_, w) in enumerate(crit) if w is None]
    if not scored:
        raise ValueError('decision에는 가중치 기준이 하나 이상 있어야 합니다.')
    total = sum(crit[k][1] for k in scored)
    if total <= 0 or any(crit[k][1] < 0 for k in scored):
        raise ValueError('decision 가중치는 0 이상이고 합이 0보다 커야 합니다.')
    weights = [crit[k][1] / total for k in scored]
    names = [r[0] for r in rows[1:]]
    passed = [all(r[k + 1].lower() in PASS for k in musts) for r in rows[1:]]
    if not any(passed):
        raise ValueError('decision: 모든 대안이 필수 기준을 충족하지 못했습니다.')
    scores = []
    for r, row in enumerate(rows[1:]):
        try:
            scores.append([float(row[k + 1]) for k in scored])
        except ValueError:
            if passed[r]:
                raise ValueError('decision 점수는 숫자입니다(1~5 또는 1~10, 높을수록 좋음. 비용은 쌀수록 높은 점수).')
            scores.append([0.0] * len(scored))  # knocked out: its scores do not count
    peak = max(max(s) for r, s in enumerate(scores) if passed[r])
    scale = 5 if peak <= 5 else 10 if peak <= 10 else 100
    sums = lambda ws: [sum(w * s for w, s in zip(ws, row)) for row in scores]
    tot = sums(weights)
    live = [r for r in range(len(names)) if passed[r]]
    order = sorted(live, key=lambda r: -tot[r]) + [r for r in range(len(names)) if not passed[r]]
    win = order[0]
    second = order[1] if len(live) > 1 else None
    flips = []
    for i, k in enumerate(scored):
        for d in (-0.1, 0.1):
            wi = min(1.0, max(0.0, weights[i] + d))
            if abs(wi - weights[i]) < 1e-9 or len(live) < 2:
                continue
            rest = 1 - weights[i]
            ws = [wi if j == i else (w * (1 - wi) / rest if rest > 1e-9 else (1 - wi) / (len(weights) - 1))
                  for j, w in enumerate(weights)]
            t = sums(ws)
            best = max(live, key=lambda r: t[r])
            if t[best] > t[win] + 1e-9:
                flips.append(f'{crit[k][0]} 가중치 {"+" if d > 0 else "−"}10%p면 {names[best]} 1위')
    first, tw, rw = width * 0.22, width * 0.13, width * 0.08
    cw = (width - first - tw - rw) / len(crit)
    rh = min(50, (height - 64) / len(rows))
    th = lambda w, body, align='center': (f'<th style="width:{w:.0f}px;background:#F3F5F7;color:{INK};font-size:14px;'
                                          f'font-weight:700;text-align:{align};padding:6px 8px;border-bottom:2px solid {INK}">{body}</th>')
    head = ([th(first, '대안', 'left')]
            + [th(cw, f'{escape(n)} <span style="color:{MUTED};font-weight:400">'
                      f'{"필수" if w is None else format(weights[scored.index(k)] * 100, ".0f") + "%"}</span>')
               for k, (n, w) in enumerate(crit)]
            + [th(tw, '가중 점수'), th(rw, '순위')])
    cells = [f'<tr style="height:{rh:.0f}px">' + ''.join(head) + '</tr>']
    best_ink = _mix(accent, INK, 0.25)
    for rank, r in enumerate(order):
        out_ = not passed[r]
        tag = (f' <span style="color:{best_ink};font-weight:700">추천</span>' if r == win
               else ' <span style="color:#B3261E;font-weight:700">탈락</span>' if out_ else '')
        tds = [f'<td style="font-size:15px;color:{MUTED if out_ else INK};font-weight:{700 if r == win else 500};padding:6px 10px;'
               f'border-bottom:1px solid #E1E5EA">{escape(names[r])}{tag}</td>']
        for k in range(len(crit)):
            raw = rows[r + 1][k + 1]
            if k in musts:
                ok = raw.lower() in PASS
                tds.append(f'<td style="background:#F3F5F7;color:{"#17734A" if ok else "#B3261E"};font-size:14px;font-weight:700;'
                           f'text-align:center;padding:6px;border-bottom:1px solid #FFFFFF">{"충족" if ok else "미충족"}</td>')
                continue
            s = scores[r][scored.index(k)]
            bg = '#F3F5F7' if out_ else _mix('#FFFFFF', accent, 0.06 + 0.5 * max(0.0, min(1.0, s / scale)))
            tds.append(f'<td style="background:{bg};color:{MUTED if out_ else _ink(bg)};font-size:15px;text-align:center;padding:6px;'
                       f'border-bottom:1px solid #FFFFFF">{escape(raw)}</td>')
        bg = accent if r == win else '#F3F5F7'
        tds.append(f'<td style="background:{bg};color:{_ink(bg) if not out_ else MUTED};font-size:16px;font-weight:700;text-align:center;'
                   f'padding:6px;border-bottom:1px solid #FFFFFF">{"–" if out_ else format(tot[r], ".2f")}</td>')
        tds.append(f'<td style="font-size:15px;color:{MUTED if out_ else INK};font-weight:700;text-align:center;padding:6px;'
                   f'border-bottom:1px solid #E1E5EA">{"탈락" if out_ else f"{rank + 1}위"}</td>')
        cells.append(f'<tr style="height:{rh:.0f}px">' + ''.join(tds) + '</tr>')
    y = top + rh * len(rows) + 10
    margin = tot[win] - tot[second] if second is not None else None
    close = f' · 1·2위 차이 {margin:.2f}점(근소)' if margin is not None and margin < 0.05 * scale else ''
    if second is None:
        verdict = f'필수 기준을 충족한 대안은 {names[win]} 하나'
    elif flips:
        verdict = f'민감도: {flips[0]}' + (f' 외 {len(flips) - 1}건' if len(flips) > 1 else '') + ' → 가중치부터 합의'
    else:
        verdict = f'민감도: 기준 가중치를 하나씩 ±10%p 바꿔도 {names[win]} 1위 유지'
    state = 'sensitive: ' + ', '.join(flips) if flips else 'robust'
    dropped = [names[r] for r in range(len(names)) if not passed[r]]
    legend = f'점수 1~{scale}(높을수록 좋음) · 가중 점수 = Σ 가중치 × 점수(만점 {scale})' + (' · 필수 기준 미충족은 탈락' if musts else '')
    return '\n'.join([
        f'<!-- framework decision: {names[win]} {tot[win]:.2f}/{scale}; {state}'
        f'{"; knocked out " + ", ".join(dropped) if dropped else ""}; free below from top {y + 64:.0f} -->', _step(1),
        f'<table data-pptx="table" style="position:absolute;left:{left:.0f}px;top:{top:.0f}px;width:{width:.0f}px;'
        f'height:{rh * len(rows):.0f}px;border-collapse:collapse;font-family:var(--font)">{"".join(cells)}</table>',
        _text(left, y, width, 20, legend, 13, MUTED),
        _step(2), _text(left, y + 26, width, 24, verdict + close, 15, '#8A5300' if flips or close or second is None else '#17734A', True)])


BSC = [('재무', 'banknote', ('재무',)), ('고객', 'users', ('고객',)), ('내부 프로세스', 'workflow', ('프로세스', '내부')),
       ('학습과 성장', 'graduation-cap', ('학습', '성장', '조직', '인재'))]


def _fit(text, w, h, sizes):
    """(size, line height, rows) of the largest size whose wrapped lines fit (w, h), as _wrap sets them."""
    parts = str(text).split('\n')
    for size in sizes:
        lh = round(size * 1.4)
        per = max(3, int((w - 4) / (size * 0.95)))
        rows = sum(max(1, math.ceil(len(p) / per)) for p in parts)
        if rows * lh <= h:
            break
    return size, lh, rows


def _bsc(items, left, top, width, height, accent):
    """Balanced scorecard as a strategy map: "관점 > 목표|지표|목표값[|이어지는 목표, …]". Four bands with finance on
    top; each objective a box with its measure and target; links run from cause to effect as glued arrows. A link
    that skips a band goes up a corridor outside the boxes (its two ends sit at the end of their bands), so no arrow
    runs through another objective. An objective without a measure, or a perspective without one, is flagged."""
    objs = []
    for item in items:
        path, *rest = [p.strip() for p in str(item).split('|')]
        if '>' not in path:
            raise ValueError(f'bsc 항목은 "관점 > 목표|지표|목표값[|이어지는 목표]"입니다: {item}')
        view, name = [p.strip() for p in path.split('>', 1)]
        band = next((k for k, (_, _, keys) in enumerate(BSC) if any(w in view for w in keys)), None)
        if band is None:
            raise ValueError(f'bsc 관점은 재무·고객·내부 프로세스·학습과 성장 중 하나입니다: {view}')
        rest += ['', '', '']
        title, hot = _focus(name)
        objs.append({'band': band, 'name': title, 'hot': hot, 'kpi': rest[0], 'goal': rest[1],
                     'to': [t.strip().rstrip('*').strip() for t in rest[2].split(',') if t.strip()]})
    ids = {o['name']: i for i, o in enumerate(objs)}
    links = []
    for i, o in enumerate(objs):
        for name in o['to']:
            if name not in ids:
                raise ValueError(f'bsc "{o["name"]}"이 잇는 "{name}"은 없는 목표입니다. 목표: {", ".join(ids)}')
            links.append((i, ids[name]))
    pin, ends, crossing = {}, {}, []  # a band-skipping link: both ends at the right (else left) end of their bands
    for i, j in links:
        if abs(objs[i]['band'] - objs[j]['band']) < 2:
            continue
        for side in ('right', 'left'):
            if all(ends.get((objs[k]['band'], side), k) == k and pin.get(k, side) == side for k in (i, j)):
                for k in (i, j):
                    ends[(objs[k]['band'], side)], pin[k] = k, side
                break
        else:
            crossing.append(f'{objs[i]["name"]}→{objs[j]["name"]}')
    lab, gap, sp = 150, 10, 16
    bh = (height - 3 * gap) / 4
    avail = width - lab - 16
    unmeasured = [o['name'] for o in objs if not o['kpi']]
    empty = [BSC[b][0] for b in range(4) if not any(o['band'] == b for o in objs)]
    check = '; '.join(filter(None, ['지표 없음 ' + ', '.join(unmeasured) if unmeasured else '',
                                    '빈 관점 ' + ', '.join(empty) if empty else '',
                                    '상자를 지나는 연결 ' + ', '.join(crossing) if crossing else '']))
    out = [f'<!-- framework bsc: {len(objs)} objectives, {len(links)} links; {"check: " + check if check else "all measured"} -->']
    boxes, rects = [], {}
    for b, (title, icon, _) in enumerate(BSC):  # the frame first: always visible
        y = top + b * (bh + gap)
        out.append(_box(left, y, width, bh, _mix('#FFFFFF', accent, 0.07), 10))
        out.append(_icon(left + 16, y + bh / 2 - 30, 24, icon, accent))
        out.append(_text(left + 16, y + bh / 2, lab - 44, 24, title, 15, INK, True))
        mine = [i for i, o in enumerate(objs) if o['band'] == b]
        mine = ([i for i in mine if pin.get(i) == 'left'] + [i for i in mine if i not in pin]
                + [i for i in mine if pin.get(i) == 'right'])
        if not mine:
            out.append(_text(left + lab, y, width - lab, bh, '목표 없음', 13, MUTED, False, 'center'))
            continue
        bw = min(260, (avail - sp * (len(mine) - 1)) / len(mine))
        x = left + lab + (avail - (bw * len(mine) + sp * (len(mine) - 1))) / 2
        for i in mine:
            rects[i] = (x, y + 10, bw, bh - 20)
            x += bw + sp
    if not links:  # no arrows given: one upward arrow says the bands read from cause (bottom) to effect (top)
        out.append(f'<i data-pptx="vector" aria-label="원인에서 결과로" style="position:absolute;left:{left + lab - 22:.0f}px;'
                   f'top:{top + 16:.0f}px;width:12px;height:{height - 32:.0f}px;display:block;color:{_mix(accent, "#FFFFFF", 0.45)}">'
                   f'<svg viewBox="0 0 12 {height - 32:.0f}" width="100%" height="100%" style="display:block"><path d="M4.5 12 L7.5 12 '
                   f'L7.5 {height - 32:.0f} L4.5 {height - 32:.0f} Z M0 13 L6 0 L12 13 Z" fill="currentColor"/></svg></i>')
    for i, o in enumerate(objs):
        x, y, w, h = rects[i]
        out.append(_step(4 - o['band']))  # the map reads bottom-up: learning first, finance last
        border = f';border:{2.5 if o["hot"] else 1.5}px solid {accent if o["hot"] else "#C9D1D9"}'
        out.append(_box(x, y, w, h, '#FFFFFF', 10, border).replace('<div ', f'<div id="bsc-{i}" ', 1))
        size, lh, rows = _fit(o['name'], w - 24, h - 44, (15, 14, 13))
        y0 = y + (h - rows * lh - 22) / 2
        out.append(_wrap(x + 12, y0, w - 24, rows * lh, o['name'], (size,), INK, True, 'center'))
        note = ' · '.join(filter(None, [o['kpi'], o['goal']]))
        out.append(_text(x + 10, y0 + rows * lh + 4, w - 20, 18, note or '⚠ 지표 없음', 12, MUTED if note else '#B3261E',
                         not note, 'center'))
    right = max(x + w for x, _, w, _ in rects.values()) + 22
    leftx = min(x for x, _, _, _ in rects.values()) - 22
    for i, j in links:
        a, t = objs[i], objs[j]
        out.append(_step(4 - t['band']))  # an arrow comes with the objective it leads to
        extra = ''
        if pin.get(i) and pin.get(i) == pin.get(j) and abs(a['band'] - t['band']) >= 2:
            sides = (pin[i], pin[i])
            extra = f' data-mid="{right if pin[i] == "right" else leftx:.1f}"'
        elif t['band'] != a['band']:
            sides = ('top', 'bottom') if t['band'] < a['band'] else ('bottom', 'top')
        else:
            sides = ('right', 'left') if rects[j][0] > rects[i][0] else ('left', 'right')
        out.append(f'<div data-pptx="connector" id="bsc-a{i}-{j}" data-from="bsc-{i}" data-to="bsc-{j}" '
                   f'data-from-side="{sides[0]}" data-to-side="{sides[1]}"{extra} data-width="1.75" style="color:{accent}"></div>')
    return '\n'.join(out)


ROADMAP = {'now': '확정·진행 중', 'next': '준비 중', 'later': '탐색 중', 'must': '반드시', 'should': '해야 함',
           'could': '있으면 좋음', "won't": '이번엔 제외'}


def _roadmap(items, left, top, width, height, accent, moscow=False):
    """Now / Next / Later: one item per column, "열 이름|과제: 설명; 과제" (2-5 columns; names default to Now, Next,
    Later). Each task is a card; nearer columns are darker (more certain). [상]/[중]/[하] tag a card's priority and a
    trailing * outlines the card that matters most. moscow: Must / Should / Could / Won't columns (Won't in grey) and,
    under them, the share of Must (DSDM keeps it at 60% or less so the plan has slack)."""
    kind = 'moscow' if moscow else 'roadmap'
    if not 2 <= len(items) <= (4 if moscow else 5):
        raise ValueError('moscow는 2~4열(Must·Should·Could·Won\'t)입니다.' if moscow else
                         'roadmap은 2~5열입니다(기본 Now·Next·Later). 열마다 "열 이름|과제: 설명; 과제".')
    cols = [_parse(i) for i in items]
    defaults = ['Must', 'Should', 'Could', "Won't"] if moscow else ['Now', 'Next', 'Later']
    n, gap, head, band = len(cols), 16, 62, 30
    cw = (width - gap * (n - 1)) / n
    most = max(1, max(len(lines) for _, lines in cols))
    avail = height - head - 12 - band - 10
    ch = min(92, (avail - 10 * (most - 1)) / most)
    if ch < 44:
        raise ValueError(f'{kind} 한 열에 과제가 {most}개라 카드가 너무 작습니다. 열마다 {int((avail + 10) / 54)}개 이하로 줄이세요.')
    yb = top + height - band + 6
    if moscow:  # how much of the scope is Must
        total = sum(len(lines) for _, lines in cols) or 1
        share = round(100 * len(cols[0][1]) / total)
        heavy = share > 60
        out = [f'<!-- framework moscow: must {share}% -->',
               _text(left, yb - 4, width, 24, f'Must {len(cols[0][1])}건 · 전체 {total}건의 {share}%'
                     + (' → 60% 이하 권장(일정에 여유가 없음)' if heavy else ''), 14, '#8A5300' if heavy else MUTED, heavy)]
    else:  # certainty: a bar from firm (left) to exploratory (right), always visible
        out = ['<!-- framework roadmap -->',
               _box(left, yb, width, 6, f'linear-gradient(90deg,{accent},{_mix(accent, "#FFFFFF", 0.8)})', 3),
               _text(left, yb + 8, width / 2, 18, '구체적·확정', 12, MUTED, True),
               _text(left + width / 2, yb + 8, width / 2, 18, '가설·탐색', 12, MUTED, True, 'right')]
    for c, (title, lines) in enumerate(cols):
        out.append(_step(c + 1))
        x = left + c * (cw + gap)
        name = title or (defaults[c] if c < len(defaults) else f'{c + 1}단계')
        grey = moscow and name.lower().replace('’', "'").startswith('won')  # Won't: out of scope this time
        fill = '#E3E7EB' if grey else accent if c == 0 else _mix(accent, '#FFFFFF', 0.5 + 0.3 * (c - 1) / max(1, n - 2))
        ink = _ink(fill)
        sub = ROADMAP.get(name.lower())
        out.append(_box(x, top, cw, head, fill, 10))
        out.append(_text(x + 16, top + (8 if sub else 0), cw - 90, 28 if sub else head, name, 19, ink, True))
        if sub:
            out.append(_text(x + 16, top + 34, cw - 90, 20, sub, 12, ink))
        out.append(_text(x + cw - 76, top, 60, head, f'{len(lines)}건', 13, ink, True, 'right'))
        for k, line in enumerate(lines):
            y = top + head + 12 + k * (ch + 10)
            hot = line.endswith('*') and not line.endswith('\\*')
            label, color, t = _mark(line[:-1].rstrip() if hot else line)
            name_, sep, desc = t.partition(': ')
            border = f';border:{2.5 if hot else 1}px solid {accent if hot else "#D5DBE1"}'
            out.append(_box(x, y, cw, ch, '#FFFFFF', 8, border))
            out.append(_box(x + 10, y + 10, 4, ch - 20, '#9AA3AD' if grey else fill if c < n - 1 else _mix(accent, '#FFFFFF', 0.45), 2))
            room = 46 if label else 0
            body = f'<b>{escape(name_)}</b>' + (f'<br><span style="color:{MUTED}">{escape(desc)}</span>' if sep else '')
            out.append(_wrap(x + 24, y + 10, cw - 36 - room, ch - 20, name_ + ('\n' + desc if sep else ''), (15, 14, 13, 12),
                             INK, False, 'left', body))
            if label:
                out.append(_box(x + cw - 12 - 36, y + 10, 36, 22, color, 11))
                out.append(_text(x + cw - 12 - 36, y + 10, 36, 22, label, 12, '#FFFFFF', True, 'center'))
    return '\n'.join(out)


def _pricing(items, left, top, width, height, accent):
    """Pricing tiers side by side: "이름|가격|대상|기능; 기능; -빠진 기능" (2-4 tiers). A name ending in * is the
    recommended plan: taller, outlined, badged. Features that every tier has move to one line under the cards, so
    each card shows what sets it apart."""
    tiers = []
    for item in items:
        p = [x.strip() for x in str(item).split('|')]
        if len(p) < 4:
            raise ValueError(f'pricing 항목은 "이름|가격|대상|기능; 기능; -빠진 기능"입니다: {item}')
        name, hot = _focus(p[0])
        feats = [t.strip() for t in '|'.join(p[3:]).replace('\n', ';').split(';') if t.strip()]
        tiers.append((name, hot, p[1], p[2], feats))
    if not 2 <= len(tiers) <= 4:
        raise ValueError('pricing은 요금제 2~4개입니다.')
    common = [f for f in tiers[0][4] if not f.startswith('-') and all(f in t[4] for t in tiers[1:])]
    n, gap, lift, foot = len(tiers), 20, 14, 30 if common else 0
    cw = (width - gap * (n - 1)) / n
    dark = _mix(accent, INK, 0.25)
    out = [f'<!-- framework pricing: {n} tiers{", shared " + str(len(common)) if common else ""} -->']
    for k, (name, hot, price, who, feats) in enumerate(tiers):
        out.append(_step(k + 1))
        x = left + k * (cw + gap)
        y = top + 12 + (0 if hot else lift)
        h = height - foot - 12 - (0 if hot else lift)
        out.append(_box(x, y, cw, h, '#FFFFFF' if hot else '#F7F8FA', 14,
                        f';border:{2.5 if hot else 1}px solid {accent if hot else "#D5DBE1"}'))
        if hot:
            out.append(_box(x + cw / 2 - 36, y - 12, 72, 24, accent, 12))
            out.append(_text(x + cw / 2 - 36, y - 12, 72, 24, '추천', 13, _ink(accent), True, 'center'))
        out.append(_text(x + 24, y + 22, cw - 48, 28, name, 20, INK, True))
        out.append(_wrap(x + 24, y + 54, cw - 48, 38, who, (13, 12), MUTED))
        out.append(_wrap(x + 24, y + 98, cw - 48, 44, price, (30, 26, 22, 18), dark, True))
        out.append(_box(x + 24, y + 150, cw - 48, 1, '#D5DBE1'))
        rest = [f for f in feats if f not in common]
        lines = [(f'<span style="color:{MUTED}">✗ {escape(f[1:].strip())}</span>' if f.startswith('-')
                  else f'<span style="color:{dark};font-weight:700">✓</span> {escape(f.rstrip("*").strip())}'
                  if not f.endswith('*') else f'<span style="color:{dark};font-weight:700">✓</span> <b>{escape(f[:-1].strip())}</b>')
                 for f in rest]
        if lines:
            out.append(_wrap(x + 24, y + 166, cw - 48, h - 182, '\n'.join('  ' + f for f in rest), (17, 16, 15, 14, 13, 12), INK,
                             False, 'left', '<br>'.join(lines)))
    if common:
        out.append(_step(n + 1))
        out.append(_text(left, top + height - 24, width, 24, '모든 요금제: ' + ' · '.join(c.rstrip('*') for c in common),
                         14, MUTED, False, 'center'))
    return '\n'.join(out)


def _golden(items, left, top, width, height, accent):
    """Golden circle (Sinek): Why in the centre, How, What outside, each explained on the right in the same colour,
    revealed from the inside out. Items in the order Why, How, What ("제목|내용; 내용", titles optional)."""
    if len(items) != 3:
        raise ValueError('golden은 3개(Why, How, What 순서)입니다.')
    names = [('WHY', '왜 하는가'), ('HOW', '어떻게 하는가'), ('WHAT', '무엇을 하는가')]
    R = min(height / 2 - 4, width * 0.2)
    cx, cy = left + R + 4, top + height / 2
    radii = [R * 0.36, R * 0.68, R]
    fills = [accent, _mix(accent, '#FFFFFF', 0.5), _mix(accent, '#FFFFFF', 0.82)]
    out = ['<!-- framework golden -->']
    for k in (2, 1, 0):  # outermost drawn first (underneath); the steps still go Why, How, What
        out.append(_step(k + 1))
        out.append(_dot(cx, cy, radii[k], fills[k], ';border:3px solid #FFFFFF'))
        ly = cy if k == 0 else cy - (radii[k - 1] + radii[k]) / 2
        out.append(_text(cx - radii[k], ly - 14, 2 * radii[k], 28, names[k][0], 20 if k == 0 else 16, _ink(fills[k]), True, 'center'))
    x0 = cx + R + 56
    rw = left + width - x0
    sp = 16
    rh = (height - 2 * sp) / 3
    for k, item in enumerate(items):
        out.append(_step(k + 1))
        title, lines = _parse(item)
        y = top + k * (rh + sp)
        out.append(_box(x0, y, rw, rh, '#F7F8FA', 10))
        out.append(_box(x0, y, 6, rh, fills[k] if k < 2 else _mix(accent, '#FFFFFF', 0.6), 3))
        out.append(_text(x0 + 24, y + 12, rw - 40, 28, title or f'{names[k][0]} · {names[k][1]}', 17,
                         _mix(accent, INK, 0.2), True))
        out.append(_bullets(x0 + 24, y + 46, rw - 48, rh - 56, lines, sizes=(18, 17, 16, 15, 14, 13)))
    return '\n'.join(out)


VPC = [('고객 업무', 'briefcase'), ('고충', 'frown'), ('기대 이익', 'smile'), ('제품·서비스', 'package'),
       ('고충 해소', 'pill'), ('이익 창출', 'sparkles')]


def _vpc(items, left, top, width, height, accent):
    """Value proposition canvas: the value map (square: products and services, gain creators, pain relievers) on
    the left, the customer profile (circle: gains, pains, jobs) on the right. Items in the order jobs, pains, gains,
    products, relievers, creators (+ the customer's name). Pains are numbered P1…, gains G1…; relievers and creators
    that name them ("P2 …") make the fit line: which pains are relieved and which gains created."""
    if len(items) not in (6, 7):
        raise ValueError('vpc는 6개(고객 업무, 고충, 기대 이익, 제품·서비스, 고충 해소, 이익 창출) + 고객 이름(선택)입니다.')
    blocks = [_parse(i) for i in items[:6]]
    who = str(items[6]).strip() if len(items) == 7 else ''
    head, foot, mid = 32, 34, 130
    s = min(height - head - foot, (width - mid) / 2)
    x_sq = left + (width - 2 * s - mid) / 2
    x_ci, y = x_sq + s + mid, top + head
    r = s / 2
    cx, cy = x_ci + r, y + r
    tint = _mix('#FFFFFF', accent, 0.08)
    out = ['', _text(x_sq, top, s, 24, '가치 지도', 16, INK, True, 'center'),
           _text(x_ci, top, s, 24, '고객 프로필' + (f' · {who}' if who else ''), 16, INK, True, 'center'),
           _box(x_sq, y, s, s, tint, 6, f';border:2px solid {accent}'), _box(x_sq + s / 2 - 1, y, 2, s, accent),
           _box(x_sq + s / 2, y + s / 2 - 1, s / 2, 2, accent),
           _dot(cx, cy, r, tint, f';border:2px solid {accent}'), _box(cx + 0.2 * r - 1, cy - 0.98 * r, 2, 1.96 * r, accent),
           _box(cx - r, cy - 1, 1.2 * r, 2, accent)]
    pains, gains = blocks[1][1], blocks[2][1]
    tag = _mix(accent, INK, 0.3)
    tags = {1: [(f'P{i + 1}', tag) for i in range(len(pains))], 2: [(f'G{i + 1}', tag) for i in range(len(gains))]}
    # regions: (title x, title y, width, bullets y, bullets height); circle text stays inside the curve
    spots = {0: (cx + 0.26 * r, cy - 0.56 * r, 0.58 * r, cy - 0.38 * r, 0.88 * r),
             2: (cx - 0.66 * r, cy - 0.8 * r, 0.8 * r, cy - 0.6 * r, 0.5 * r),
             1: (cx - 0.66 * r, cy + 0.08 * r, 0.8 * r, cy + 0.26 * r, 0.46 * r),
             3: (x_sq + 14, y + 14, s / 2 - 28, y + 52, s - 66),
             5: (x_sq + s / 2 + 14, y + 14, s / 2 - 28, y + 52, s / 2 - 62),
             4: (x_sq + s / 2 + 14, y + s / 2 + 14, s / 2 - 28, y + s / 2 + 52, s / 2 - 62)}
    for k in range(6):
        out.append(_step(k + 1))
        tx, ty, tw, by, bh = spots[k]
        title, lines = blocks[k]
        name, icon = VPC[k]
        out.append(_icon(tx, ty + 3, 20, icon, accent))
        out.append(_text(tx + 26, ty, tw - 26, 26, title or name, 15, INK, True))
        out.append(_bullets(tx, by, tw, bh, lines, sizes=(14, 13, 12), tags=tags.get(k)))
    used = lambda k, letter: {int(m) for line in blocks[k][1] for m in re.findall(rf'(?<![A-Za-z]){letter}(\d+)', line)}
    hit_p, hit_g = used(4, 'P'), used(5, 'G')
    fit = 'not linked'
    out.append(_step(7))
    w = mid - 30
    out.append(f'<i data-pptx="vector" aria-label="적합" style="position:absolute;left:{x_sq + s + 15:.0f}px;top:{cy - 14:.0f}px;'
               f'width:{w:.0f}px;height:28px;display:block;color:{accent}"><svg viewBox="0 0 {w:.0f} 28" width="100%" height="100%" '
               f'style="display:block"><path d="M0 14 L14 0 L14 9 L{w - 14:.0f} 9 L{w - 14:.0f} 0 L{w:.0f} 14 L{w - 14:.0f} 28 '
               f'L{w - 14:.0f} 19 L14 19 L14 28 Z" fill="currentColor"/></svg></i>')
    out.append(_text(x_sq + s, cy + 18, mid, 22, '적합', 14, _mix(accent, INK, 0.2), True, 'center'))
    if hit_p or hit_g:
        miss_p = [f'P{i}' for i in range(1, len(pains) + 1) if i not in hit_p]
        miss_g = [f'G{i}' for i in range(1, len(gains) + 1) if i not in hit_g]
        line = (f'고충 {len(pains)}개 중 {len(pains) - len(miss_p)}개 해소' + (f'({"·".join(miss_p)} 남음)' if miss_p else '')
                + f' · 기대 이익 {len(gains)}개 중 {len(gains) - len(miss_g)}개 창출' + (f'({"·".join(miss_g)} 남음)' if miss_g else ''))
        fit = line
        out.append(_text(left, top + height - 24, width, 24, '적합도: ' + line, 15,
                         '#8A5300' if miss_p or miss_g else '#17734A', True, 'center'))
    out[0] = f'<!-- framework vpc: fit {fit} -->'
    return '\n'.join(out)


# ---------- market size, funnel, impact/effort, MoSCoW, scenarios ----------

def _amount(text):
    """The first number in the text with its unit: '연 43만 원' -> 430000, '1.8조 원' -> 1.8e12."""
    m = re.search(r'([+-]?[\d,]*\.?\d+)\s*(조|억|만|천|%p|%)?', str(text))
    return float(m.group(1).replace(',', '')) * _UNITS.get(m.group(2) or '', 1) if m else None


def _korean(v):
    """1.806e12 -> '1.8조', 5.4e10 -> '540억', 637000 -> '63.7만'."""
    for unit, base in (('조', 1e12), ('억', 1e8), ('만', 1e4)):
        if abs(v) >= base:
            return f'{v / base:,.1f}'.rstrip('0').rstrip('.') + unit
    return f'{v:,.0f}'


MARKET = [('TAM', '전체 시장'), ('SAM', '유효 시장'), ('SOM', '수익 시장')]


def _tam(items, left, top, width, height, accent):
    """TAM / SAM / SOM: "이름|규모|정의[|산출 근거]" x 3, largest first. Nested circles (fixed proportions: the real
    ratios would hide SOM) and rows with each level's share of the one above. A basis written as a product
    ("420만 가구 × 연 43만 원", "SAM × 3%") is recomputed and compared with the stated size; sizes that do not shrink
    from TAM to SOM, and a SOM above 20% of SAM, are flagged."""
    if len(items) != 3:
        raise ValueError('tam은 3개(TAM, SAM, SOM 순서), 각각 "이름|규모|정의[|산출 근거]"입니다.')
    rows = []
    for k, item in enumerate(items):
        p = [x.strip() for x in str(item).split('|')] + ['', '', '']
        name = p[0] or MARKET[k][0]
        value = _amount(p[1])
        if value is None:
            raise ValueError(f'tam 규모는 숫자입니다(예: 1.8조 원, 540억): {item}')
        rows.append({'name': name, 'size': p[1], 'value': value, 'what': p[2], 'basis': p[3]})
    named = {r['name'].upper(): r['value'] for r in rows}
    notes, checks = [], []
    for k, r in enumerate(rows):
        note = ''
        if '×' in r['basis'] or '*' in r['basis']:
            factors = [f.strip() for f in re.split(r'[×*]', r['basis'])]
            vals = [named.get(f.upper(), _amount(f)) for f in factors]
            if all(v is not None for v in vals):
                got = math.prod(vals)
                off = abs(got - r['value']) / r['value'] if r['value'] else 0
                note = f'= {_korean(got)}' + (f' ⚠ 규모와 {off:.0%} 차이' if off > 0.05 else '')
                if off > 0.05:
                    checks.append(f'{r["name"]} 근거 {off:.0%}')
        if k and r['value'] > rows[k - 1]['value']:
            checks.append(f'{r["name"]} > {rows[k - 1]["name"]}')
        notes.append(note)
    share = [None] + [rows[k]['value'] / rows[k - 1]['value'] if rows[k - 1]['value'] else 0 for k in (1, 2)]
    if share[2] and share[2] > 0.2:
        checks.append(f'SOM {share[2]:.0%} of SAM')
    out = [f'<!-- framework tam: {"numbers add up" if not checks else "numbers check: " + ", ".join(checks)} -->']
    R = min(height / 2 - 4, width * 0.21)
    cx, bottom = left + R + 4, top + height / 2 + R
    radii = [R, R * 0.66, R * 0.36]
    fills = [_mix(accent, '#FFFFFF', 0.82), _mix(accent, '#FFFFFF', 0.5), accent]
    labels = [bottom - 1.66 * R, bottom - 1.02 * R, bottom - 0.36 * R]
    x0 = cx + R + 56
    rw, sp = left + width - x0, 14
    rh = (height - 2 * sp) / 3
    for k, r in enumerate(rows):
        out.append(_step(k + 1))
        ink = _ink(fills[k])
        out.append(_dot(cx, bottom - radii[k], radii[k], fills[k], ';border:3px solid #FFFFFF'))
        out.append(_text(cx - radii[k], labels[k] - 24, 2 * radii[k], 24, r['name'], 16, ink, True, 'center'))
        out.append(_text(cx - radii[k], labels[k], 2 * radii[k], 26, r['size'], 18, ink, True, 'center'))
        y = top + k * (rh + sp)
        out.append(_box(x0, y, rw, rh, '#F7F8FA', 10))
        out.append(_box(x0, y, 6, rh, fills[k] if k else _mix(accent, '#FFFFFF', 0.6), 3))
        sub = MARKET[k][1] if r['name'].upper() == MARKET[k][0] else ''
        out.append(_text(x0 + 22, y + 10, rw - 200, 24, f'{r["name"]}{" · " + sub if sub else ""}', 15, _mix(accent, INK, 0.2), True))
        if share[k] is not None:
            bad = r['value'] > rows[k - 1]['value'] or (k == 2 and share[k] > 0.2)
            out.append(_text(x0 + rw - 190, y + 10, 174, 24, f'{rows[k - 1]["name"]}의 {share[k] * 100:.1f}%', 15,
                             '#B3261E' if bad else INK, True, 'right'))
        out.append(_text(x0 + 22, y + 36, rw - 44, 34, r['size'], 24, INK, True))
        body = r['what'] + (f'\n근거: {r["basis"]} {notes[k]}'.rstrip() if r['basis'] else '')
        warn = '⚠' in notes[k]
        html = escape(r['what']) + (f'<br><span style="color:{"#8A5300" if warn else MUTED}">근거: {escape(r["basis"])} '
                                    f'{escape(notes[k])}</span>' if r['basis'] else '')
        out.append(_wrap(x0 + 22, y + 74, rw - 44, rh - 82, body, (14, 13, 12), INK, False, 'left', html))
    if share[2] and share[2] > 0.2:
        out.append(_text(left, top + height - 20, 2 * R + 8, 20, f'SOM이 SAM의 {share[2]:.0%}: 점유 가정의 근거 확인', 12,
                         '#8A5300', True, 'center'))
    return '\n'.join(out)


AARRR = ['획득', '활성화', '유지', '추천', '수익']


def _aarrr(items, left, top, width, height, accent):
    """Funnel with numbers: "단계|사용자 수[|설명][|목표 전환율]" (or just the number: stages default to AARRR). Bars are
    as wide as the count (centred), each step shows its conversion from the one above, the lowest one is marked 최대
    이탈, a step under its target conversion is marked 미달, and the overall conversion sits underneath."""
    if not 2 <= len(items) <= 7:
        raise ValueError('aarrr는 2~7단계입니다. 단계마다 "단계|사용자 수[|설명][|목표 전환율]".')
    stages = []
    for k, item in enumerate(items):
        p = [x.strip() for x in str(item).split('|')]
        if len(p) == 1:
            p = [AARRR[k] if k < 5 else f'{k + 1}단계', p[0]]
        p += ['', '']
        v = _amount(p[1])
        if v is None or v < 0:
            raise ValueError(f'aarrr 사용자 수는 숫자입니다: {item}')
        goal = _amount(p[3]) if p[3] else None
        if goal is not None and goal > 1:  # "40" means 40%
            goal /= 100
        stages.append((p[0], p[1], p[2], v, goal))
    rates = [None] + [stages[k][3] / stages[k - 1][3] if stages[k - 1][3] else 0 for k in range(1, len(stages))]
    worst = min(range(1, len(stages)), key=lambda k: rates[k])  # a stage larger than the one before is no drop
    short = [stages[k][0] for k in range(1, len(stages)) if stages[k][4] is not None and rates[k] < stages[k][4]]
    goals = any(s[4] is not None for s in stages[1:])
    lab, tail, foot = 170, 190 if goals else 150, 30
    bx, bw = left + lab, width - lab - tail
    rh = (height - foot) / len(stages)
    bar = min(54, rh * 0.68)
    out = [f'<!-- framework aarrr: worst {stages[worst - 1][0]}→{stages[worst][0]} {rates[worst]:.1%}'
           f'{"; below target " + ", ".join(short) if short else ""} -->']
    for k, (name, count, what, v, goal) in enumerate(stages):
        out.append(_step(k + 1))
        y = top + k * rh
        by = y + (rh - bar) / 2
        share = max(0.1, min(1.0, v / stages[0][3])) if stages[0][3] else 0.1
        w = bw * share
        fill = _mix(accent, '#FFFFFF', 0.4 * k / max(1, len(stages) - 1))
        out.append(_text(left, by - (8 if what else 0), lab - 16, 26, name, 17, INK, True))
        if what:
            out.append(_text(left, by + 18, lab - 16, 20, what, 12, MUTED))
        out.append(_box(bx + (bw - w) / 2, by, w, bar, fill, 8))
        inside = w > 110 and _contrast(_ink(fill), fill) >= 4.5  # a mid-tone bar: the number goes beside it
        out.append(_text(bx + (bw - w) / 2 if inside else bx + (bw + w) / 2 + 8, by, w if inside else 140, bar, count, 17,
                         _ink(fill) if inside else INK, True, 'center' if inside else 'left'))
        if not k:
            continue
        rx = left + width - tail + 16
        if rates[k] > 1:  # e.g. revenue counted apart from referrals: more than the stage above
            out.append(_text(rx, y - 14, tail - 16, 24, f'↑ {rates[k]:.1f}배', 15, MUTED, True))
            continue
        below = goal is not None and rates[k] < goal
        bad = k == worst or below
        out.append(_text(rx, y - 14, tail - 16, 24, f'↓ {rates[k] * 100:.1f}%', 16, '#B3261E' if bad else _mix(accent, INK, 0.3), True))
        notes = ([f'목표 {goal * 100:g}%' + (' 미달' if below else '')] if goal is not None else []) + (['최대 이탈'] if k == worst else [])
        if notes:
            out.append(_text(rx, y + 9, tail - 16, 18, ' · '.join(notes), 12, '#B3261E' if bad else MUTED, bad))
    last = stages[-1][3] / stages[0][3] if stages[0][3] else 0
    out.append(_step(len(stages) + 1))
    out.append(_text(left, top + height - 24, width, 24, f'전체 전환 {last * 100:.1f}% ({stages[0][0]} → {stages[-1][0]})', 15,
                     _mix(accent, INK, 0.2), True, 'center'))
    return '\n'.join(out)


QUADS = [('빠른 성과', 'Quick win', 0.24), ('핵심 과제', 'Major project', 0.12), ('틈새 과제', 'Fill-in', 0.05),
         ('보류', 'Thankless', 0.0)]


def _priority(items, left, top, width, height, accent):
    """Impact / effort: "과제|효과|노력" (1-5 or 1-10). Quick wins (high impact, low effort) come first, then major
    projects, fill-ins and thankless tasks; within each, higher impact and lower effort first. Dots carry that
    rank, and the list on the right says which quadrant each task falls in. "과제|도달|영향|확신|노력" (도달 인원,
    영향 0.25~3, 확신 %, 노력 인월) ranks by RICE score instead."""
    parts = [[x.strip() for x in str(item).split('|')] for item in items]
    if parts and all(len(p) >= 5 for p in parts):
        rows = []
        for p in parts:
            reach, impact, conf, effort = _amount(p[1]), _amount(p[2]), _amount(p[3]), _amount(p[4])
            if None in (reach, impact, conf, effort):
                raise ValueError(f'RICE 항목은 "과제|도달|영향|확신|노력"입니다: {"|".join(p)}')
            conf = conf if conf <= 1 else conf / 100  # "80%" is 0.8 already; "80" means 80%
            rows.append((p[0], reach, impact, conf, effort))
        return _rice(rows, left, top, width, height, accent)
    tasks = []
    for item in items:
        p = [x.strip() for x in str(item).split('|')] + ['', '']
        try:
            tasks.append([p[0], float(p[1]), float(p[2])])
        except ValueError:
            raise ValueError(f'priority 항목은 "과제|효과|노력"(1~5 또는 1~10), RICE는 "과제|도달|영향|확신|노력"입니다: {item}')
    if not tasks:
        raise ValueError('priority 항목이 없습니다.')
    top_v = max(max(t[1], t[2]) for t in tasks)
    lo, hi = 1, (5 if top_v <= 5 else 10)
    mid = (lo + hi) / 2
    quad = lambda t: (0 if t[2] < mid else 1) if t[1] >= mid else (2 if t[2] < mid else 3)
    tasks.sort(key=lambda t: (quad(t), -t[1], t[2]))
    side, axis = min(height - 30, width * 0.52, width - 330), 36  # the ranked list keeps ~280px beside the matrix
    gx, gy, gs = left + axis + 8, top, side - 30
    out = [f'<!-- framework priority: quick wins {sum(quad(t) == 0 for t in tasks)} -->']
    for q, (ko, en, tint) in enumerate(QUADS):
        x, y = gx + (q % 2) * gs / 2, gy + (q // 2) * gs / 2
        out.append(_box(x + 3, y + 3, gs / 2 - 6, gs / 2 - 6, _mix('#FFFFFF', accent, tint) if tint else '#F1F3F5', 8))
        out.append(_text(x + 14, y + 10, gs / 2 - 28, 22, f'{ko} · {en}', 13, _mix(accent, INK, 0.35), True))
    out.append(_text(gx, gy + gs + 4, gs, 22, '노력 →', 13, INK, True, 'center'))
    out.append(_vertical(left, gy, axis, gs, '효과↑'))
    seen = {}
    lx = gx + gs + 40
    lw = left + width - lx
    lh = min(44, (height - 10) / len(tasks))
    for n, (name, impact, effort) in enumerate(tasks, 1):
        out.append(_step(n))
        e, i = min(hi, max(lo, effort)), min(hi, max(lo, impact))  # inside its own quadrant, below the quadrant's name
        x = (gx + 24 + (e - lo) / (mid - lo) * (gs / 2 - 48)) if e < mid else (gx + gs / 2 + 24 + (e - mid) / (hi - mid) * (gs / 2 - 48))
        y = (gy + gs / 2 - 24 - (i - mid) / (hi - mid) * (gs / 2 - 72)) if i >= mid else (gy + gs - 24 - (i - lo) / (mid - lo) * (gs / 2 - 72))
        dup = seen.get((round(x), round(y)), 0)  # the same scores: side by side, not on top of each other
        seen[(round(x), round(y))] = dup + 1
        x += dup * 24
        q = quad([name, impact, effort])
        fill = accent if q == 0 else INK if q == 1 else '#6B7684'
        out.append(_dot(x, y, 11, fill, ';border:2px solid #FFFFFF'))
        out.append(_text(x - 11, y - 11, 22, 22, str(n), 12, '#FFFFFF', True, 'center'))
        ly = top + (n - 1) * lh
        out.append(_dot(lx + 11, ly + lh / 2, 11, fill))
        out.append(_text(lx, ly + lh / 2 - 11, 22, 22, str(n), 12, '#FFFFFF', True, 'center'))
        out.append(_text(lx + 32, ly, lw - 190, lh, name, 15, INK, True))
        out.append(_text(lx + lw - 150, ly, 150, lh, f'{QUADS[q][0]} · 효과 {impact:g} 노력 {effort:g}', 12,
                         _mix(accent, INK, 0.3) if q == 0 else MUTED, q == 0, 'right'))
    return '\n'.join(out)


def _scenario(items, left, top, width, height, accent):
    """Scenario planning: two uncertainties as axes, four futures. Items: "가로축 이름|왼쪽 끝|오른쪽 끝",
    "세로축 이름|아래 끝|위 끝", then the scenarios top-left, top-right, bottom-left, bottom-right as "이름|내용; 내용"
    (a name ending in * is the base case; "(40%)" in the names are probabilities, which should add up to 100%)."""
    if len(items) != 6:
        raise ValueError('scenario는 6개입니다: "가로축|왼쪽|오른쪽", "세로축|아래|위", 시나리오 4개(왼쪽 위, 오른쪽 위, 왼쪽 아래, 오른쪽 아래).')
    ax = [[x.strip() for x in str(i).split('|')] + ['', ''] for i in items[:2]]
    if not all(a[1] and a[2] for a in ax):
        raise ValueError('scenario 축은 "축 이름|낮은 쪽|높은 쪽"입니다(예: "규제|완화|강화").')
    (xn, xl, xr), (yn, yl, yh) = ax[0][:3], ax[1][:3]
    odds = [re.search(r'(\d+(?:\.\d+)?)\s*%', _parse(i)[0] or '') for i in items[2:]]
    total = sum(float(m.group(1)) for m in odds if m) if all(odds) else None
    off = total is not None and abs(total - 100) > 0.5
    out = [f'<!-- framework scenario{": probabilities add up to " + format(total, "g") + "%" if total is not None else ""} -->']
    side, row, gap = 104, 28, 16
    gx, gy = left + side, top + row
    gw, gh = width - 2 * side, height - 2 * row
    cw, ch = (gw - gap) / 2, (gh - gap) / 2
    line = _mix(accent, '#FFFFFF', 0.35)
    out.append(_box(gx + cw + gap / 2 - 1, gy - 4, 2, gh + 8, line))
    out.append(_box(left + side - 18, gy + ch + gap / 2 - 1, gw + 36, 2, line))
    out.append(_text(gx, top, gw, 22, f'▲ {yh} · {yn}', 14, INK, True, 'center'))
    out.append(_text(gx, top + height - 22, gw, 22, f'▼ {yl} · {yn}', 14, INK, True, 'center'))
    out.append(_wrap(left, gy + ch + gap / 2 - 40, side - 24, 80, f'◀ {xl}\n{xn}', (14, 13), INK, True, 'right'))
    out.append(_wrap(left + width - side + 24, gy + ch + gap / 2 - 40, side - 24, 80, f'{xr} ▶\n{xn}', (14, 13), INK, True, 'left'))
    if off:
        out.append(_text(gx + gw - 260, top, 260, 22, f'⚠ 확률 합 {total:g}%', 13, '#B3261E', True, 'right'))
    for k, item in enumerate(items[2:]):
        out.append(_step(k + 1))
        title, lines = _parse(item)
        x, y = gx + (k % 2) * (cw + gap), gy + (k // 2) * (ch + gap)
        tint = _mix('#FFFFFF', accent, 0.14 if k == 1 else 0.07)
        out.append(_block(x, y, cw, ch, title or f'시나리오 {k + 1}', lines, accent, tint))
    return '\n'.join(out)


# ---------- which framework for what: pptkit html frameworks [목적 단어] ----------

GUIDE = {  # kind: (name, "purpose. search words", one example that runs as it is)
    'swot': ('SWOT', '내부 강점·약점과 외부 기회·위협 정리. 현황 분석 전략 경쟁 환경',
             ['[상] 픽업 거점 120곳; 재구매율 62%', '앱 이탈률 48%', '[+] 1인 가구 증가', '[-] 대형 플랫폼 진출']),
    'tows': ('TOWS', 'SWOT 요인을 엮어 SO·WO·ST·WT 전략 도출. 전략 대안 SWOT',
             ['거점 120곳', '앱 이탈', '1인 가구', '플랫폼 진출', '거점을 픽업 허브로', '가입 간소화', '지역 특화로 방어', '비수도권 철수 검토']),
    '3c': ('3C', '고객·자사·경쟁사 비교(넷째 항목이면 핵심 성공 요인 벤 다이어그램). 시장 경쟁 차별화 고객',
           ['1인 가구 35%; 소량 선호', '산지 직거래 210곳', '대형 플랫폼: 가격 우위']),
    '4p': ('4P/7P', '마케팅 믹스(--4c면 고객 관점). 마케팅 제품 가격 유통 판촉',
           ['소포장 신선 박스', '월 19,900원', '픽업 매장 120곳', '맘카페 체험단']),
    'pest': ('PEST(LE)', '거시 환경 분석. 외부 환경 정치 경제 사회 기술 법 규제',
             ['로컬푸드 지원 조례', '외식 물가 상승', '1인 가구 증가', '수요 예측 AI']),
    '5forces': ('5 Forces', '산업 구조와 매력도(힘의 강도 [상]·[중]·[하]). 경쟁 산업 진입 대체재 교섭력 수익성',
                ['[상] 대형 플랫폼 3사', '[중] 지역 스타트업', '[하] 밀키트', '[중] 농가 직거래', '[상] 가격 비교 쉬움']),
    'bmc': ('비즈니스 모델 캔버스', '사업 모델 9요소(--notes면 포스트잇). 사업계획 수익 모델 비즈니스',
            ['농가 210곳', '산지 검수', '물류 거점', '산지 직송 신선', '구독 관리', '앱·픽업 매장', '1~2인 가구', '물류비 35%', '월 구독료']),
    'lean': ('린 캔버스', '초기 사업 가설 9칸. 스타트업 창업 MVP 문제 해결책',
             ['장볼 시간 없음', '구독 박스', '재구매율', '산지 직송 2일', '농가 독점 계약', '맘카페', '맞벌이 가구', '물류비', '구독료']),
    'journey': ('고객 여정 지도', '단계별 행동·접점·감정·불편·기회. 고객 경험 UX 서비스 개선 여정',
                ['인지|검색|SNS|1|가격 없음|가격 표시', '가입|회원가입|앱|-1.5|단계 많음|간소화', '첫 주문|결제|앱|0.5|배송비|첫 주문 무료']),
    'okr': ('OKR', '목표와 핵심 결과의 진척(시작값 기준 진척, KR 수 점검). 성과 목표 관리 KPI',
            ['지역 1위 신선 구독|수도권 밖 확장', '구독 가구|8200|12000|6000|성장팀', '재구매율(%)|62|70|55', '불량률(%)|0.9|0.5↓|1.4']),
    'asis': ('AS-IS / TO-BE', '현재와 개선 후 비교. 업무 개선 프로세스 혁신 DX 전환',
             ['주문|전화·문자 주문|앱 3단계 주문|처리 시간 -70%', '재고|주 1회 엑셀|실시간 연동|품절 -45%']),
    'tree': ('로직 트리', '문제를 원인·해결책으로 쪼개기. 이슈 원인 분석 MECE 문제 해결',
             ['매출 감소 > 고객 감소 > 신규 유입 둔화', '매출 감소 > 고객 감소 > 이탈 증가*', '매출 감소 > 객단가 하락 > 할인 확대']),
    'kpitree': ('KPI 트리', '지표를 곱·합으로 분해하고 숫자 검산. KPI 매출 구조 지표 체계 분해',
                ['매출|1,321억|+12%|×', '매출 > 고객 수|63.7만|+8%', '매출 > 객단가|20.7만 원|+4%']),
    'risk': ('리스크 매트릭스', '가능성×영향 점수 순위, 대응·담당과 대응 후 잔여 리스크(CSV 가능). 위험 리스크 관리 대응',
             ['물류 파업|2|5|대체 물류사|물류팀|1,4', '앱 장애|3|4|이중화|개발팀|2,2', '가격 급등|4|3|장기 계약']),
    'raci': ('RACI', '업무별 역할과 책임, 규칙 점검·업무량(CSV 가능). 역할 분담 R&R 책임 조직 거버넌스',
             ['업무|기획팀|개발팀|운영팀', '요구사항 정의|A|R|C', '시범 운영|R|C|A']),
    'bcg': ('BCG 매트릭스', '사업 포트폴리오: 성장률×점유율, 사분면별 매출 비중 점검. 사업부 포트폴리오 투자 배분',
            ['구독|18|1.6|420', '픽업|9|0.6|180', '밀키트|14|0.3|60', '매장|4|1.2|300']),
    'ansoff': ('앤소프 매트릭스', '성장 방향: 시장·제품의 신규 여부와 투자 배분(합·다각화 비중 점검). 성장 전략 확장 신사업 다각화',
               ['시장 침투 (50%)|구독 가구 확대', '제품 개발 (25%)|밀키트 PB', '시장 개발 (15%)|부산·대구 진출', '다각화 (10%)|B2B 급식']),
    'valuechain': ('가치 사슬', '활동별 가치·원가의 원천, 원가 비중과 마진. 운영 원가 경쟁우위 프로세스',
                   ['인프라 (5%)|경영 지원', '인사 (6%)|큐레이터 육성', '기술 (8%)|수요 예측', '조달 (4%)|농가 계약', '구매 물류 (12%)|산지 입고',
                    '운영 (21%)|검수·소분', '출하 물류 (24%)|콜드체인 배송', '마케팅 (10%)|구독 마케팅', '서비스 (2%)|CS·반품']),
    'fishbone': ('피시본', '문제의 원인을 범주별로, 핵심 원인(*) 표시. 원인 분석 품질 불량 특성요인도',
                 ['배송 지연', '사람|신입 기사 이탈; 교육 부족*', '방법|경로 수기 배정*', '설비|냉장 차량 부족']),
    'positioning': ('포지셔닝 맵', '두 축에서 우리와 경쟁사의 위치, 매출 원 크기와 목표 위치. 경쟁 차별화 브랜드 포지셔닝',
                    ['저가|고가|범용|전문|매출', '우리*|1|2|300|3,3', 'A사|-3|-2|900', 'B사|3|-1|500']),
    'stakeholder': ('이해관계자 맵', '영향력×관심도로 관리 방식, 태도(지지·중립·반대)와 관리 방안. 이해관계자 설득 커뮤니케이션 협상',
                    ['경영진|9|8|+|월간 보고', '지자체|8|7|-|개별 면담', '협회|4|9|0|정보 공유']),
    '7s': ('맥킨지 7S', '조직 요소의 정합성, 정렬 안 된 요소(!) 표시. 조직 진단 변화 관리 문화',
           ['가치|신선함', '전략|지역 확장', '구조!|본사 중심', '시스템|산지 추적', '스타일|현장 중심', '인력|큐레이터 20명', '기술|수요 예측']),
    'persona': ('페르소나', '대표 고객 한 사람과 성향 막대. 고객 타깃 UX 사용자',
                ['김지은|34세 · 회사원|장 볼 시간이 없어요', '목표|주 3회 집밥', '불편|소량이 비쌈', '행동|퇴근길 앱 주문', '채널|맘카페',
                 '가격 민감|품질 중시|70', '계획 구매|즉흥 구매|60']),
    'empathy': ('공감 지도', '고객의 생각·감정·행동. 고객 이해 인터뷰 UX 사용자',
                ['신선한 걸 먹이고 싶다', '마트 전단', '친구 추천', '퇴근길 앱 검색', '가격 비교 피로', '시간 절약', '김지은']),
    'gap': ('갭 분석', '현재와 목표의 차이·달성률, 중요도를 곱한 개선 순서. 격차 개선 만족도 진단',
            ['산지 신뢰도|3.1|4.5|점|5', '앱 편의|2.8|4.2|점|3', '가격 만족|3.5|3.6|점|2', '불량률|3.1|1.5↓|%|4']),
    'minto': ('민토 피라미드', '상황·문제·질문(SCQ)에서 결론과 근거 구조로, 근거 하나뿐인 묶음 점검. 보고서 논리 메시지 설득 결론',
              ['S: 수도권 구독 성장', 'C: 신규 가입 둔화', 'Q: 어디로 확장?', '확장한다 > 수요가 있다 > 1인 가구 35%',
               '확장한다 > 할 수 있다 > 생산자 210곳', '확장한다 > 남는다 > 18개월 손익분기']),
    'decision': ('의사결정 매트릭스', '대안을 가중치 점수로 비교, 필수 기준 탈락과 민감도 확인(CSV 가능). 업체 선정 대안 평가 비교 선택',
                 ['대안|보안 인증:필수|비용:30|품질:40|속도:30', 'A사|O|3|4|5', 'B사|O|5|4|2', 'C사|X|5|5|5']),
    'bsc': ('균형성과표', '재무·고객·프로세스·학습 목표와 지표를 인과로 연결. 전략 지도 성과 관리 KPI 목표',
            ['재무 > 매출 성장|매출 증가율|+15%', '고객 > 재구매 확대|재구매율|70%|매출 성장',
             '프로세스 > 산지 직송|직송 비중|60%|재구매 확대', '학습 > 데이터 역량|분석 인력|5명|산지 직송']),
    'roadmap': ('Now/Next/Later 로드맵', '시점별 과제와 확실성. 로드맵 일정 계획 제품 단계',
                ['Now|구독 개편: 품목 자유 변경', 'Next|산지 라이브', 'Later|지역 확장']),
    'pricing': ('요금제 비교', '요금제·패키지별 가격과 기능(추천 강조). 가격 플랜 패키지 상품 구성',
                ['라이트|월 9,900원|1~2인|주 1회 배송; -품목 선택', '스탠다드*|월 19,900원|3~4인|주 2회 배송; 품목 선택']),
    'golden': ('골든 서클', '왜·어떻게·무엇을. 비전 미션 브랜드 스토리 존재 이유',
               ['산지와 가까운 식탁', '산지 직송과 수요 예측', '신선 식품 구독']),
    'vpc': ('가치 제안 캔버스', '고객의 고충·기대와 제품의 적합도. 가치 제안 고객 문제 PMF 적합',
            ['저녁 차리기', '시간 없음; 금방 상함', '산지 확인', '구독 박스', 'P1 픽업 30분; P2 2일 신선', 'G1 생산자 정보']),
    'tam': ('TAM/SAM/SOM', '시장 규모와 비율, 산출 근거 검산. 시장 규모 사업계획 투자 유치',
            ['TAM|12조 원|국내 신선식품 온라인', 'SAM|1.8조 원|수도권 1~2인 가구|420만 가구 × 연 43만 원', 'SOM|540억 원|3년 내 점유|SAM × 3%']),
    'aarrr': ('AARRR 퍼널', '단계별 사용자 수, 전환율과 최대 이탈, 목표 전환율 미달. 퍼널 전환 그로스 마케팅 지표 이탈',
              ['획득|120,000|앱 설치', '활성화|48,000|첫 주문|50%', '유지|21,600|30일 재구매|40%', '추천|3,200|초대', '수익|15,000|유료 구독']),
    'priority': ('효과·노력 매트릭스', '과제 우선순위(빠른 성과부터, 다섯 칸이면 RICE 점수). 우선순위 과제 선정 실행 계획 퀵윈',
                 ['결제 단계 축소|5|2', '지역 확장|5|5', '배너 교체|2|1', '레거시 이전|2|5']),
    'moscow': ('MoSCoW', "범위 우선순위 Must·Should·Could·Won't(Must 비율 점검). 요구사항 범위 MVP 기능 우선순위",
               ['결제; 구독 관리', '픽업 예약', '산지 라이브', '해외 배송']),
    'ipa': ('IPA 중요도-만족도', '설문 항목을 중요도×만족도 평균으로 나눠 집중 개선 항목 찾기. 만족도 설문 고객 개선 우선순위 IPA',
            ['배송 속도|4.6|3.1', '신선도|4.8|4.5', '가격|4.2|3.4', '포장|3.1|4.2', '앱 편의|3.5|3.0']),
    'errc': ('ERRC 그리드', '블루오션 네 가지 행동: 제거·감소·증가·창조(빈 칸 점검). 블루오션 차별화 혁신 원가 가치',
             ['업계 수준의 매장 인테리어', '품목 수; 할인 행사', '산지 정보; 신선도 보장', '생산자 라이브 주문']),
    'canvas': ('전략 캔버스', '요인별 점수로 우리와 경쟁사의 가치 곡선 비교(차별화 정도 점검). 블루오션 가치 곡선 경쟁 비교 차별화',
               ['가격|품목 수|배송 속도|산지 정보|소량 구성', '우리*|3|2|3|5|5', '대형 마트|4|5|2|1|2', '온라인 플랫폼|4|4|5|2|3']),
    'stp': ('STP', '시장 세분화·표적·포지셔닝(표적 몫과 매력도 점검). 타깃 고객 세그먼트 마케팅 전략 포지셔닝',
            ['1인 가구*|420만 가구|5|퇴근 후 간편식', '맞벌이 부부|310만 가구|4|주말 장보기', '시니어|280만 가구|3|건강 식단',
             'P: 퇴근길 30분, 산지에서 바로 온 한 끼']),
    'pdca': ('PDCA', '계획·실행·점검·개선 순환(지금 단계 표시). 개선 활동 품질 관리 실행 점검 사이클',
             ['#배송 지연 줄이기', '배차 기준 정리; 목표 정시율 95%', '새 배차표 2주 시범', '점검*|정시율 91%; 오전 지연 집중',
              '오전 물량 분산; 다음 주기 재측정']),
    '5why': ('5 Why', '"왜?"를 거듭해 근본 원인과 대책 찾기. 원인 분석 근본 원인 문제 해결 재발 방지',
             ['새벽 배송 지연 12%', '출발이 30분 늦다', '포장이 늦게 끝난다', '입고 검수가 수기로 진행된다', '대책: 검수 스캐너 도입']),
    'pareto': ('파레토 분석', '원인을 건수순으로, 누적 80%까지 핵심 소수. 불량 원인 품질 클레임 80/20 우선순위',
               ['포장 파손|42', '배송 지연|31', '품목 누락|12', '신선도|8', '기타|7']),
    'breakeven': ('손익분기 분석', '고정비·단가·변동비로 손익분기 판매량·매출, 안전 한계와 민감도. 손익분기점 BEP 사업계획 수익성 원가',
                  ['고정비|1.2억 원', '단가|2만 원', '변동비|8천 원', '판매량|1.4만 개']),
    'logic': ('로직 모델', '투입·활동·산출·성과·영향과 측정 지표(정부 과제·사업 계획). 성과 체계 사업 계획서 정부 지원 사회적 가치 지표',
              ['예산 3억; 코디네이터 4명', '농가 교육; 판로 매칭', '교육 120회; 매칭 300건; 지표: 수료율',
               '농가 소득 증가; 지표: 소득 +15%', '지역 먹거리 순환; 지표: 지역 조달률']),
    'scenario': ('시나리오 플래닝', '두 불확실성 축과 네 가지 미래(확률 합 점검). 시나리오 불확실성 리스크 미래 대응',
                 ['규제|완화|강화', '수요|정체|성장', '빠른 확장 (30%)|거점 2배', '기준 성장 (40%)*|계획대로',
                  '보수 운영 (20%)|비용 절감', '방어 (10%)|핵심 지역 집중']),
}


def guide(words=None):
    """`pptkit html frameworks`: every kind in one line; with words (목적, 종류 이름) the best matches with a command
    that runs as it is, so choosing a frame costs a few lines instead of the whole reference."""
    words = [w for w in ' '.join(words or []).split() if w]
    found = []
    for n, (kind, (name, use, example)) in enumerate(GUIDE.items()):
        hay = f'{kind} {name} {use}'.lower()
        score = 0
        for w in words:  # "우선순위를" still finds 우선순위
            w = w.lower()
            score += 3 if w == kind else 1 if any(v in hay for v in {w, w[:-1] if len(w) > 2 else w, w[:-2] if len(w) > 3 else w}) else 0
        if words and not score:
            continue
        found.append((-score, n, kind, name, use.split('. ')[0], example))
    if not found:
        return f'"{" ".join(words)}"에 맞는 프레임워크가 없습니다. 전체 목록: pptkit html frameworks'
    found.sort()
    lines = []
    for _, _, kind, name, use, example in found[:6] if words else found:
        lines.append(f'{kind} · {name}: {use}')
        if words:
            lines.append('  pptkit html framework ' + kind + ' ' + ' '.join(f'"{e}"' for e in example))
    lines.append('항목 형식은 예시를 따라 바꾸면 된다. 공통: --takeaway "시사점" --source "출처" --reveal(발표용), 표 자료는 파일 하나(.csv·.xlsx)'
                 if words else '목적으로 고르기(예시 명령 포함): pptkit html frameworks 우선순위 / pptkit html frameworks swot')
    return '\n'.join(lines)


def _segment(ax, ay, bx, by, color, label, dash=True, width=2):
    """A straight (dashed) line from (ax, ay) to (bx, by): moves from today to the target, before and after."""
    x0, y0 = min(ax, bx) - 6, min(ay, by) - 6
    w, h = abs(bx - ax) + 12, abs(by - ay) + 12
    return (f'<i data-pptx="vector" aria-label="{escape(label)}" style="position:absolute;left:{x0:.0f}px;top:{y0:.0f}px;'
            f'width:{w:.0f}px;height:{h:.0f}px;display:block;color:{color}"><svg viewBox="0 0 {w:.1f} {h:.1f}" width="100%" '
            f'height="100%" style="display:block"><path d="M{ax - x0:.1f} {ay - y0:.1f} L{bx - x0:.1f} {by - y0:.1f}" fill="none" '
            f'stroke="currentColor" stroke-width="{width}"{" stroke-dasharray=" + chr(34) + "6 5" + chr(34) if dash else ""}/></svg></i>')


ATTITUDE = {'+': ('지지', '#17734A'), '지지': ('지지', '#17734A'), '0': ('중립', '#6B7684'), '중립': ('중립', '#6B7684'),
            '-': ('반대', '#B3261E'), '−': ('반대', '#B3261E'), '반대': ('반대', '#B3261E')}


SCQ = {'s': '상황', '상황': '상황', 'c': '문제', '문제': '문제', '과제': '문제', 'q': '질문', '질문': '질문'}


PASS = {'o', 'y', 'yes', '1', 'pass', '통과', '충족', '예', '✓', '○'}


IPA = [('집중 개선', 'Concentrate here', 0.24), ('현상 유지', 'Keep up', 0.1), ('점진 개선', 'Low priority', 0.0),
       ('과잉 투자', 'Possible overkill', 0.04)]


def _ipa(items, left, top, width, height, accent):
    """Importance-performance analysis: "항목|중요도|만족도" (any scale, e.g. survey means on 1-5). The cross sits on the
    averages, so the quadrants split the items against each other: important but unsatisfying (집중 개선) first, with
    its gap (중요도 − 만족도); then keep up, low priority and possible overkill. Dots carry the rank of the list."""
    rows = []
    for item in items:
        p = [x.strip() for x in str(item).split('|')] + ['', '']
        try:
            rows.append((p[0], float(p[1]), float(p[2])))
        except ValueError:
            raise ValueError(f'ipa 항목은 "항목|중요도|만족도"입니다(예: "배송 속도|4.6|3.2"): {item}')
    if not 3 <= len(rows) <= 12:
        raise ValueError('ipa는 항목 3~12개입니다(셋 이상이어야 평균으로 사분면을 나눌 수 있습니다).')
    mi = sum(r[1] for r in rows) / len(rows)
    mp = sum(r[2] for r in rows) / len(rows)
    quad = lambda r: (0 if r[2] < mp else 1) if r[1] >= mi else (2 if r[2] < mp else 3)
    rows.sort(key=lambda r: (quad(r), -(r[1] - r[2]), -r[1]))
    focus = [r[0] for r in rows if quad(r) == 0]
    span = lambda vs: (min(vs), max(vs)) if max(vs) > min(vs) else (min(vs) - 1, max(vs) + 1)
    (plo, phi), (ilo, ihi) = span([r[2] for r in rows]), span([r[1] for r in rows])
    pad = lambda lo, hi: (lo - (hi - lo) * 0.12, hi + (hi - lo) * 0.12)
    (plo, phi), (ilo, ihi) = pad(plo, phi), pad(ilo, ihi)
    axis = 36
    side = min(height - 30, width * 0.52, width - 330)  # the list keeps ~280px beside the plot
    gx, gy, gs = left + axis + 8, top, side - 30
    px = lambda v: gx + (v - plo) / (phi - plo) * gs
    py = lambda v: gy + gs - (v - ilo) / (ihi - ilo) * gs
    cx, cy = px(mp), py(mi)
    out = [f'<!-- framework ipa: focus {", ".join(focus) if focus else "none"}; mean importance {mi:.2f}, performance {mp:.2f} -->']
    cells = [(gx, gy, cx - gx, cy - gy), (cx, gy, gx + gs - cx, cy - gy), (gx, cy, cx - gx, gy + gs - cy), (cx, cy, gx + gs - cx, gy + gs - cy)]
    marks, seen_ = [], {}  # where the dots will be, so the quadrant names keep off them
    for r in rows:
        x, y = px(r[2]), py(r[1])
        dup = seen_.get((round(x / 12), round(y / 12)), 0)
        seen_[(round(x / 12), round(y / 12))] = dup + 1
        marks.append((x + dup * 24 - 13, y - 13, 26, 26))
    hit = lambda a, b: a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]
    for q, ((x, y, w, h), (ko, en, tint)) in enumerate(zip(cells, IPA)):
        out.append(_box(x + 2, y + 2, max(w - 4, 1), max(h - 4, 1), _mix('#FFFFFF', accent, tint) if tint else '#F1F3F5', 6))
        if w > 90 and h > 30:  # the name sits in a corner away from the cross, then any corner free of dots
            nw = len(ko) * 13 + 8
            outer = ('l' if q % 2 == 0 else 'r', 't' if q < 2 else 'b')
            corners = [outer] + [c for c in (('l', 't'), ('r', 't'), ('l', 'b'), ('r', 'b')) if c != outer]
            spot = lambda c: ((x + 10) if c[0] == 'l' else (x + w - 10 - nw), (y + 8) if c[1] == 't' else (y + h - 28))
            c = next((c for c in corners if not any(hit((*spot(c), nw, 20), m) for m in marks)), outer)
            tx, ty = spot(c)
            out.append(_text(tx, ty, nw, 20, ko, 13, _mix(accent, INK, 0.35), True, 'left' if c[0] == 'l' else 'right'))
    out.append(_box(gx, cy - 0.75, gs, 1.5, '#6B7684'))
    out.append(_box(cx - 0.75, gy, 1.5, gs, '#6B7684'))
    out.append(_text(gx, gy + gs + 4, gs, 22, f'만족도 → (평균 {mp:.2f})', 13, INK, True, 'center'))
    out.append(_vertical(left, gy, axis, gs, '중요도↑'))
    seen = {}
    lx = gx + gs + 40
    lw = left + width - lx
    lh = min(44, (height - 30) / len(rows))
    for n, r in enumerate(rows, 1):
        name, imp, perf = r
        q = quad(r)
        out.append(_step(n))
        x, y = px(perf), py(imp)
        dup = seen.get((round(x / 12), round(y / 12)), 0)  # near-identical scores: side by side
        seen[(round(x / 12), round(y / 12))] = dup + 1
        x += dup * 24
        fill = accent if q == 0 else INK if q == 1 else '#6B7684'
        out.append(_dot(x, y, 11, fill, ';border:2px solid #FFFFFF'))
        out.append(_text(x - 11, y - 11, 22, 22, str(n), 12, '#FFFFFF', True, 'center'))
        ly = top + (n - 1) * lh
        out.append(_dot(lx + 11, ly + lh / 2, 11, fill))
        out.append(_text(lx, ly + lh / 2 - 11, 22, 22, str(n), 12, '#FFFFFF', True, 'center'))
        gap = f' · 차이 {imp - perf:+.1f}' if q == 0 else ''
        mid = ly + lh / 2
        out.append(_text(lx + 32, mid - 19, lw - 32, 20, name, 14, INK, True))
        out.append(_text(lx + 32, mid + 1, lw - 32, 18, f'{IPA[q][0]} · 중요도 {imp:g} · 만족도 {perf:g}{gap}', 12,
                         _mix(accent, INK, 0.3) if q == 0 else MUTED, q == 0))
    out.append(_step(len(rows) + 1))
    msg = (f'집중 개선: {", ".join(focus)}' if focus else '중요도가 평균 이상인데 만족도가 평균 미만인 항목은 없습니다')
    out.append(_text(lx, top + height - 26, lw, 24, msg, 14, _mix(accent, INK, 0.2) if focus else MUTED, True))
    return '\n'.join(out)


ERRC = [('제거', 'Eliminate'), ('감소', 'Reduce'), ('증가', 'Raise'), ('창조', 'Create')]


def _errc(items, left, top, width, height, accent):
    """Blue ocean four actions, in the order 제거, 감소, 증가, 창조 (each "요인; 요인", or "제목|요인; 요인"). Eliminate and
    reduce sit in the cost column, raise and create in the value column; an action left empty is reported, since a
    new value curve needs all four questions answered."""
    if len(items) != 4:
        raise ValueError('errc는 4개입니다: 제거, 감소, 증가, 창조 (각각 "요인; 요인").')
    gap, band = 16, 36
    cw, ch = (width - gap) / 2, (height - band - 10 - gap) / 2
    empty = [ERRC[i][0] for i, item in enumerate(items) if not _parse(item)[1]]
    out = [f'<!-- framework errc{": check 빈 칸 " + ", ".join(empty) if empty else ""} -->']
    sides = (('원가 ↓   제거 · 감소', '#6B7684'), ('가치 ↑   증가 · 창조', accent))
    for c, (label, tint) in enumerate(sides):
        x = left + c * (cw + gap)
        out.append(_box(x, top, cw, band, _mix('#FFFFFF', tint, 0.16), 8))
        out.append(_text(x + 16, top, cw - 32, band, label, 15, _mix(tint, INK, 0.35), True))
    place = {0: (0, 0), 1: (0, 1), 2: (1, 0), 3: (1, 1)}  # 제거 over 감소 | 증가 over 창조
    for i, item in enumerate(items):
        out.append(_step(i + 1))
        c, r = place[i]
        x, y = left + c * (cw + gap), top + band + 10 + r * (ch + gap)
        head = '#6B7684' if c == 0 else accent
        title, lines = _parse(item)
        out.append(_block(x, y, cw, ch, title or ERRC[i][0], lines, accent, _mix('#FFFFFF', head, 0.07), ERRC[i][1], head=head,
                          letter=ERRC[i][1][0]))
        if not lines:
            out.append(_text(x + 16, y + 64, cw - 32, 24, '비어 있음: 이 질문에도 답해야 새 가치 곡선이 나옵니다', 14, '#8A5300', True))
    return '\n'.join(out)


CURVES = ['#6B7684', '#B07A2A', '#4F6FA8', '#8B5FA8', '#3F8A7A']


def _strategy(items, left, top, width, height, accent):
    """Strategy canvas: first "요인|요인|…" (what the industry competes on), then "이름|점수|점수…" for each offering
    (1-5 or 1-10, higher is more; a name ending in * is us). Each offering is a value curve. Under it: the factors
    where our curve rises above or drops below the others' average the most, and a warning when it hugs them."""
    factors = [c.strip() for c in str(items[0]).split('|') if c.strip()]
    if len(factors) < 3 or len(items) < 3:
        raise ValueError('canvas는 첫 항목 "요인|요인|요인…"(3개 이상) 다음 "이름|점수|점수…"(둘 이상)입니다.')
    rows = []
    for item in items[1:]:
        p = [x.strip() for x in str(item).split('|')]
        if len(p) != len(factors) + 1:
            raise ValueError(f'canvas 점수 칸 수가 요인 수({len(factors)})와 다릅니다: {item}')
        try:
            rows.append((p[0].rstrip('*').strip(), p[0].endswith('*'), [float(v) for v in p[1:]]))
        except ValueError:
            raise ValueError(f'canvas 점수는 숫자입니다: {item}')
    hi = 5 if max(v for r in rows for v in r[2]) <= 5 else 10
    us = next((r for r in rows if r[1]), None)
    others = [r for r in rows if r is not us]
    summary, state = None, ''
    if us and others:
        diff = [us[2][k] - sum(o[2][k] for o in others) / len(others) for k in range(len(factors))]
        spread = sum(abs(d) for d in diff) / len(diff)
        up = sorted((k for k in range(len(factors)) if diff[k] > 0), key=lambda k: -diff[k])[:2]
        down = sorted((k for k in range(len(factors)) if diff[k] < 0), key=lambda k: diff[k])[:2]
        state = (f'; divergence {spread:.1f}; raise {", ".join(factors[k] for k in up) or "none"}; '
                 f'cut {", ".join(factors[k] for k in down) or "none"}')
        if spread < hi * 0.1:
            summary = (f'⚠ 경쟁 곡선과 거의 같습니다(평균 차이 {spread:.1f}점): 제거·창조할 요인을 찾으세요', '#8A5300')
            state += '; check: 곡선 차별화 부족'
        else:
            parts = [f'차별화 {" · ".join(f"{factors[k]} +{diff[k]:.1f}" for k in up)}' if up else '',
                     f'덜어낸 요인 {" · ".join(f"{factors[k]} −{-diff[k]:.1f}" for k in down)}' if down else '']
            summary = (' | '.join(p for p in parts if p) + f' (경쟁 평균 대비, 평균 차이 {spread:.1f}점)', _mix(accent, INK, 0.25))
    axis, legend, labels = 40, 30, 56
    gx, gy = left + axis, top + legend
    gw, gh = width - axis, height - legend - labels - (30 if summary else 0)
    col = gw / len(factors)
    px = lambda k: gx + col * (k + 0.5)
    py = lambda v: gy + gh - max(0.0, min(hi, v)) / hi * gh
    out = [f'<!-- framework canvas: {len(rows)} curves{state} -->', _box(gx, gy, gw, gh, '#F7F8FA', 6)]
    for v in range(0, hi + 1, 1 if hi == 5 else 2):
        y = py(v)
        out.append(_box(gx, y, gw, 1, '#E1E5EA'))
        out.append(_text(left, y - 9, axis - 10, 18, str(v), 12, MUTED, False, 'right'))
    out.append(_text(left, gy - legend, 140, 22, '높음 ↑', 12, MUTED, True))
    for k, name in enumerate(factors):
        out.append(_wrap(px(k) - col / 2 + 4, gy + gh + 8, col - 8, labels - 8, name, (14, 13, 12), INK, True, 'center'))
    lx = left + width
    for n, (name, mine, _) in reversed(list(enumerate(rows))):  # legend right-aligned at the top
        w = sum(14 if ord(c) > 127 else 8 for c in name) + 34
        lx -= w + 12
        color = accent if mine else CURVES[[r for r in rows if not r[1]].index(rows[n]) % len(CURVES)]
        out.append(_box(lx, gy - legend + 10, 22, 3 if not mine else 4, color))
        out.append(_text(lx + 28, gy - legend, w - 28, 22, name, 13, accent if mine else INK, True))
    order = sorted(range(len(rows)), key=lambda n: rows[n][1])  # ours drawn last, on top
    for step, n in enumerate(order, 1):
        name, mine, vals = rows[n]
        color = accent if mine else CURVES[[r for r in rows if not r[1]].index(rows[n]) % len(CURVES)]
        out.append(_step(step))
        pts = [(px(k), py(v)) for k, v in enumerate(vals)]
        x0, y0 = min(p[0] for p in pts) - 6, min(p[1] for p in pts) - 6
        w, h = max(p[0] for p in pts) - x0 + 6, max(p[1] for p in pts) - y0 + 6
        d = ' '.join(f'{"M" if i == 0 else "L"}{x - x0:.1f} {y - y0:.1f}' for i, (x, y) in enumerate(pts))
        out.append(f'<i data-pptx="vector" aria-label="{escape(name)} 가치 곡선" style="position:absolute;left:{x0:.0f}px;'
                   f'top:{y0:.0f}px;width:{w:.0f}px;height:{max(h, 12):.0f}px;display:block;color:{color}"><svg viewBox="0 0 {w:.1f} '
                   f'{max(h, 12):.1f}" width="100%" height="100%" style="display:block"><path d="{d}" fill="none" stroke="currentColor" '
                   f'stroke-width="{3.5 if mine else 2}" stroke-linejoin="round"/></svg></i>')
        for x, y in pts:
            out.append(_dot(x, y, 6 if mine else 4.5, color, ';border:2px solid #FFFFFF'))
    if summary:
        out.append(_step(len(rows) + 1))
        out.append(_text(gx, top + height - 26, gw, 24, summary[0], 14, summary[1], True))
    return '\n'.join(out)


def _stp(items, left, top, width, height, accent):
    """Segmentation, targeting, positioning: segments "세그먼트|규모|매력도 1-5[|특징]" (a name ending in * is the
    target), then "P: 포지셔닝 문장". Segment bars follow size; the target card shows its share of the whole, and a
    more attractive segment left out, or no target at all, is reported."""
    segs, statement = [], ''
    for item in items:
        m = re.match(r'\s*(P|포지셔닝)\s*[:：]\s*(.+)', str(item), re.I)
        if m:
            statement = m.group(2).strip()
            continue
        p = [x.strip() for x in str(item).split('|')] + ['', '', '']
        size = _amount(p[1]) if p[1] else None
        try:
            score = float(p[2]) if p[2] else None
        except ValueError:
            raise ValueError(f'stp 세그먼트는 "세그먼트|규모|매력도 1-5[|특징]"입니다: {item}')
        segs.append({'name': p[0].rstrip('*').strip(), 'target': p[0].endswith('*'), 'size': size, 'label': p[1],
                     'score': score, 'note': p[3]})
    if len(segs) < 2:
        raise ValueError('stp는 세그먼트 둘 이상("세그먼트|규모|매력도")과 "P: 포지셔닝 문장"입니다.')
    checks = []
    if not any(s['target'] for s in segs):
        best = max(segs, key=lambda s: s['score'] or 0)
        best['target'] = True
        checks.append(f'표적 미지정 → 매력도 가장 높은 {best["name"]}')
    targets = [s for s in segs if s['target']]
    top_score = max((s['score'] or 0) for s in targets)
    better = [s['name'] for s in segs if not s['target'] and (s['score'] or 0) > top_score]
    if better:
        checks.append(f'표적보다 매력도 높은 {", ".join(better)}')
    if not statement:
        checks.append('포지셔닝 문장 없음')
    total = sum(s['size'] or 0 for s in segs)
    share = sum(s['size'] or 0 for s in targets) / total if total else None
    out = [f'<!-- framework stp: target {", ".join(s["name"] for s in targets)}'
           f'{f" {share:.0%} of total" if share is not None else ""}{"; check: " + "; ".join(checks) if checks else ""} -->']
    gap = 28
    ws = [width * 0.4, width * 0.26, width - width * 0.66 - 2 * gap]
    xs = [left, left + ws[0] + gap, left + ws[0] + ws[1] + 2 * gap]
    heads = [('S', '세분화', 'Segmentation'), ('T', '표적', 'Targeting'), ('P', '포지셔닝', 'Positioning')]
    for i, (letter, ko, en) in enumerate(heads):
        fill = _mix('#FFFFFF', accent, 0.14 + 0.22 * i)
        out.append(f'<div data-pptx="shape" data-shape="chevron" style="position:absolute;left:{xs[i]:.0f}px;top:{top:.0f}px;'
                   f'width:{ws[i] + (gap if i < 2 else 0):.0f}px;height:40px;background:{fill};--tip:16px"></div>')
        out.append(_text(xs[i] + 22, top, ws[i] - 30, 40, f'{letter}  {ko} · {en}', 15, _ink(fill), True))
    body = top + 54
    bh = height - 54
    out.append(_step(1))
    rh = min(64, bh / len(segs))
    biggest = max((s['size'] or 0) for s in segs) or 1
    for k, s in enumerate(segs):
        y = body + k * rh
        hot = s['target']
        out.append(_box(xs[0], y + 2, ws[0], rh - 6, _mix('#FFFFFF', accent, 0.12) if hot else '#F3F5F7', 8,
                        f';border:2px solid {accent}' if hot else ''))
        out.append(_text(xs[0] + 14, y + 4, ws[0] * 0.42, rh / 2 - 2, s['name'], 15, INK, True))
        if s['note']:
            out.append(_text(xs[0] + 14, y + rh / 2 - 2, ws[0] * 0.42, rh / 2 - 6, s['note'], 12, MUTED))
        bx, bw = xs[0] + ws[0] * 0.46, ws[0] * 0.3
        if s['size']:
            out.append(_box(bx, y + rh / 2 - 9, max(6, bw * s['size'] / biggest), 14, accent if hot else '#9AA3AD', 4))
        out.append(_text(bx, y + rh / 2 + 6, bw, 16, s['label'], 12, MUTED))
        if s['score'] is not None:
            out.append(_text(xs[0] + ws[0] * 0.78, y + 2, ws[0] * 0.2, rh - 6, f'매력도 {s["score"]:g}', 13,
                             _mix(accent, INK, 0.3) if hot else MUTED, hot, 'right'))
    out.append(_step(2))
    out.append(_box(xs[1], body, ws[1], bh, _mix('#FFFFFF', accent, 0.1), 10, f';border:2px solid {accent}'))
    y = body + 18
    for s in targets:
        out.append(_text(xs[1] + 18, y, ws[1] - 36, 30, s['name'], 20, _mix(accent, INK, 0.3), True))
        detail = ' · '.join(x for x in (s['label'], f'매력도 {s["score"]:g}' if s['score'] is not None else '') if x)
        out.append(_text(xs[1] + 18, y + 32, ws[1] - 36, 20, detail, 13, MUTED))
        if s['note']:
            out.append(_wrap(xs[1] + 18, y + 56, ws[1] - 36, 44, s['note'], (14, 13, 12), INK))
        y += 112
    if share is not None:
        out.append(_text(xs[1] + 18, body + bh - 92, ws[1] - 36, 20, '전체 시장에서 차지하는 몫', 13, MUTED))
        out.append(_text(xs[1] + 18, body + bh - 68, ws[1] - 36, 50, f'{share:.0%}', 40, _mix(accent, INK, 0.2), True))
    out.append(_step(3))
    out.append(_box(xs[2], body, ws[2], bh, accent, 10))
    ink = _ink(accent)
    out.append(_text(xs[2] + 22, body + 16, ws[2] - 44, 22, '우리는 이렇게 기억되고 싶다', 13, ink, True))
    if statement:
        out.append(_wrap(xs[2] + 22, body + 52, ws[2] - 44, bh - 70, f'“{statement}”', (24, 22, 20, 18, 16), ink, True))
    if checks:
        out.append(_text(xs[0], top + height + 6, width, 20, '⚠ ' + ' · '.join(checks), 13, '#8A5300', True))
    return '\n'.join(out)


PDCA = [('P', '계획', 'Plan'), ('D', '실행', 'Do'), ('C', '점검', 'Check'), ('A', '개선', 'Act')]


def _pdca(items, left, top, width, height, accent):
    """Plan-Do-Check-Act: four items "내용; 내용" (or "제목|내용; 내용"; a title ending in * is where the team is now),
    and an optional first item "#주제" for the centre. Arrows go round clockwise, Act back to Plan."""
    topic = ''
    if items and str(items[0]).startswith('#'):
        topic, items = str(items[0])[1:].strip(), items[1:]
    if len(items) != 4:
        raise ValueError('pdca는 4개입니다: Plan, Do, Check, Act (앞에 "#주제"를 더할 수 있음).')
    gap = 84
    cw, ch = (width - gap) / 2, (height - gap) / 2
    spots = [(0, 0), (1, 0), (1, 1), (0, 1)]  # P top-left, D top-right, C bottom-right, A bottom-left: clockwise
    now = next((PDCA[i][2] for i, item in enumerate(items) if _focus(_parse(item)[0] or '')[1]), None)
    out = [f'<!-- framework pdca{": now " + now if now else ""} -->']
    for i, item in enumerate(items):
        out.append(_step(i + 1))
        c, r = spots[i]
        x, y = left + c * (cw + gap), top + r * (ch + gap)
        title, lines = _parse(item)
        name, hot = _focus(title or PDCA[i][1])
        head = _mix(accent, '#FFFFFF', 0.12 * i)
        card = _block(x, y, cw, ch, name + ('*' if hot else ''), lines, accent, _mix('#FFFFFF', head, 0.08), PDCA[i][2],
                      letter=PDCA[i][0], head=head)
        out.append(card.replace('<div ', f'<div id="pdca-{i}" ', 1))
        if hot:
            out.append(_box(x + cw - 96, y - 12, 84, 24, '#B3261E', 12))
            out.append(_text(x + cw - 96, y - 12, 84, 24, '지금 여기', 12, '#FFFFFF', True, 'center'))
    links = [(0, 1, 'right', 'left'), (1, 2, 'bottom', 'top'), (2, 3, 'left', 'right'), (3, 0, 'top', 'bottom')]
    out.append(_step(5))
    for a, b, sa, sb in links:
        out.append(f'<div data-pptx="connector" data-from="pdca-{a}" data-to="pdca-{b}" data-from-side="{sa}" '
                   f'data-to-side="{sb}" data-width="3" style="color:{_mix(accent, "#FFFFFF", 0.25)}"></div>')
    cx, cy = left + cw + gap / 2, top + ch + gap / 2
    r = min(gap / 2 + 26, 70)
    out.append(_dot(cx, cy, r, '#FFFFFF', f';border:3px solid {accent}'))
    out.append(_wrap(cx - r + 14, cy - 24, 2 * r - 28, 48, topic or '지속 개선', (15, 14, 13, 12), _mix(accent, INK, 0.3), True,
                     'center'))
    return '\n'.join(out)


def _five_why(items, left, top, width, height, accent):
    """5 Whys: the problem first, then each answer to "왜?" in turn (2-5), the last one being the root cause; an item
    starting "대책:" (or 조치:) is the countermeasure, shown beside the root cause. Fewer than three whys, or no
    countermeasure, is reported."""
    fix = ''
    rest = []
    for item in items:
        m = re.match(r'\s*(대책|조치|개선)\s*[:：]\s*(.+)', str(item))
        if m:
            fix = m.group(2).strip()
        else:
            rest.append(str(item).strip())
    if len(rest) < 3 or len(rest) > 6:
        raise ValueError('5why는 문제 하나와 "왜?"의 답 2~5개, 그리고 "대책: …"입니다.')
    problem, whys = rest[0], rest[1:]
    checks = ([f'왜 {len(whys)}번뿐: 더 물어 근본 원인까지'] if len(whys) < 3 else []) + ([] if fix else ['대책 없음'])
    out = [f'<!-- framework 5why: root {whys[-1]}{"; check: " + "; ".join(checks) if checks else ""} -->']
    n = len(rest)
    gap = 26
    bh = min(70, (height - gap * (n - 1)) / n)
    cw = width * 0.6
    for k, text in enumerate(rest):
        out.append(_step(k + 1))
        y = top + k * (bh + gap)
        root = k == n - 1
        if k == 0:
            fill, border = accent, ''
        else:
            fill = _mix('#FFFFFF', '#B3261E', 0.08) if root else '#F3F5F7'
            border = ';border:2px solid #B3261E' if root else ''
        out.append(_box(left, y, cw, bh, fill, 8, border).replace('<div ', f'<div id="why-{k}" ', 1))
        tag = '문제' if k == 0 else ('근본 원인' if root else f'왜 {k}')
        ink = _ink(fill)
        out.append(_text(left + 14, y, 88, bh, tag, 13, ink if k == 0 else ('#B3261E' if root else _mix(accent, INK, 0.3)), True))
        out.append(_wrap(left + 106, y + 6, cw - 120, bh - 12, text, (17, 16, 15, 14, 13), ink if k == 0 else INK, k == 0 or root))
        if k:
            out.append(f'<div data-pptx="connector" data-from="why-{k - 1}" data-to="why-{k}" data-from-side="bottom" '
                       f'data-to-side="top" data-width="2" style="color:#9AA3AD"></div>')
            out.append(_text(left + cw / 2 + 10, y - gap, 60, gap, '왜?', 12, MUTED, True))
    if fix:
        out.append(_step(n + 1))
        x = left + cw + 60
        y = top + (n - 1) * (bh + gap)
        h = max(bh, 140)
        y = min(y, top + height - h)
        out.append(_box(x, y, left + width - x, h, _mix('#FFFFFF', '#17734A', 0.1), 10, ';border:2px solid #17734A')
                   .replace('<div ', '<div id="why-fix" ', 1))
        out.append(_text(x + 16, y + 10, 200, 22, '대책', 14, '#17734A', True))
        out.append(_wrap(x + 16, y + 38, left + width - x - 32, h - 48, fix, (17, 16, 15, 14, 13), INK, True))
        out.append(f'<div data-pptx="connector" data-from="why-{n - 1}" data-to="why-fix" data-from-side="right" '
                   f'data-to-side="left" data-width="2.5" style="color:#17734A"></div>')
    if checks:
        out.append(_text(left + cw + 60, top, left + width - (left + cw + 60), 40, '⚠ ' + ' · '.join(checks), 13, '#8A5300', True))
    return '\n'.join(out)


def _pareto(items, left, top, width, height, accent):
    """Pareto: "원인|건수" (any order; 기타 stays last). Bars sorted by count, the cumulative share as a line on the
    right axis, the 80% line, and the vital few (the causes that reach 80%) in the accent; the list on the right
    says how few causes make most of the problem."""
    rows = []
    for item in items:
        p = [x.strip() for x in str(item).split('|')]
        v = _amount(p[1]) if len(p) > 1 else None
        if v is None or v < 0:
            raise ValueError(f'pareto 항목은 "원인|건수"입니다: {item}')
        rows.append((p[0], v, p[1]))
    if len(rows) < 3:
        raise ValueError('pareto는 원인이 셋 이상이어야 합니다.')
    rows.sort(key=lambda r: (r[0] in ('기타', '그 외'), -r[1]))
    total = sum(r[1] for r in rows) or 1
    cum, acc = [], 0
    for r in rows:
        acc += r[1]
        cum.append(acc / total)
    named = sum(r[0] not in ('기타', '그 외') for r in rows)  # 기타 is not a cause: it is never one of the vital few
    few = next((i + 1 for i, c in enumerate(cum[:named]) if c >= 0.8 - 1e-9), named)
    rest = sum(r[1] for r in rows[named:]) / total
    check = f'; check: 기타 {rest:.0%}: 원인을 더 나누세요' if rest >= 0.15 else ''
    out = [f'<!-- framework pareto: vital few {", ".join(r[0] for r in rows[:few])} ({few} of {len(rows)} causes, '
           f'{cum[few - 1]:.0%}){check} -->']
    axis, side, labels = 52, width * 0.3, 52
    gx, gw = left + axis, width - side - axis - 44
    gy, gh = top + 10, height - labels - 10
    top_v = max(r[1] for r in rows) * 1.1
    col = gw / len(rows)
    py = lambda v: gy + gh - v / top_v * gh
    pc = lambda c: gy + gh - c * gh
    out.append(_box(gx, gy + gh, gw, 1.5, '#9AA3AD'))
    for f in (0, 0.5, 1):
        out.append(_text(left, py(top_v * f / 1.1) - 9, axis - 8, 18, f'{top_v * f / 1.1:,.0f}', 12, MUTED, False, 'right'))
    for c in (0, 0.5, 1):
        out.append(_text(gx + gw + 6, pc(c) - 9, 40, 18, f'{c:.0%}', 12, MUTED))
    out.append(_box(gx, pc(0.8), gw, 1.5, '#D98880'))  # the 80% line
    out.append(_text(gx + gw + 6, pc(0.8) - 9, 40, 18, '80%', 12, '#B3261E', True))
    out.append(_step(1))
    for k, (name, v, label) in enumerate(rows):
        x = gx + k * col
        fill = accent if k < few else '#C9CED6'
        out.append(_box(x + col * 0.14, py(v), col * 0.72, gy + gh - py(v), fill, 3))
        out.append(_wrap(x + 2, gy + gh + 6, col - 4, 22, name, (13, 12, 11), INK, k < few, 'center'))
        out.append(_text(x + 2, gy + gh + 30, col - 4, 18, f'{v:,.0f}', 12, MUTED, False, 'center'))
    out.append(_step(2))
    pts = [(gx + (k + 0.5) * col, pc(c)) for k, c in enumerate(cum)]
    x0, y0 = pts[0][0] - 6, min(p[1] for p in pts) - 6
    w, h = pts[-1][0] - x0 + 6, max(p[1] for p in pts) - y0 + 6
    d = ' '.join(f'{"M" if i == 0 else "L"}{x - x0:.1f} {y - y0:.1f}' for i, (x, y) in enumerate(pts))
    out.append(f'<i data-pptx="vector" aria-label="누적 비율" style="position:absolute;left:{x0:.0f}px;top:{y0:.0f}px;'
               f'width:{w:.0f}px;height:{h:.0f}px;display:block;color:{INK}"><svg viewBox="0 0 {w:.1f} {h:.1f}" width="100%" '
               f'height="100%" style="display:block"><path d="{d}" fill="none" stroke="currentColor" stroke-width="2.5" '
               f'stroke-linejoin="round"/></svg></i>')
    for k, (x, y) in enumerate(pts):
        out.append(_dot(x, y, 5, INK, ';border:2px solid #FFFFFF'))
        if k < few or k == len(pts) - 1:  # on a white chip: the first points often sit over a dark bar
            out.append(_box(x - 22, y - 27, 44, 19, '#FFFFFF', 9))
            out.append(_text(x - 22, y - 27, 44, 19, f'{cum[k]:.0%}', 12, INK, True, 'center'))
    out.append(_step(3))
    sx = left + width - side + 12
    sw = side - 12
    out.append(_text(sx, top, sw, 22, '핵심 소수 (누적 80%까지)', 14, _mix(accent, INK, 0.25), True))
    lh = min(34, (height - 140) / max(few, 1))
    for k in range(few):
        y = top + 32 + k * lh
        out.append(_dot(sx + 9, y + lh / 2, 9, accent))
        out.append(_text(sx - 0, y + lh / 2 - 9, 18, 18, str(k + 1), 11, _ink(accent), True, 'center'))
        out.append(_text(sx + 26, y, sw - 90, lh, rows[k][0], 15, INK, True))
        out.append(_text(sx + sw - 64, y, 64, lh, f'{rows[k][1] / total:.0%}', 14, MUTED, True, 'right'))
    y = top + 40 + few * lh
    out.append(_wrap(sx, y, sw, top + height - y, f'원인 {len(rows)}개 중 {few}개({few / len(rows):.0%})가 전체 {total:,.0f}건의 '
                     f'{cum[few - 1]:.0%}를 차지합니다. 이 {few}개부터 해결합니다.'
                     + (f'\n⚠ 기타가 {rest:.0%}입니다: 원인을 더 나눠야 핵심 소수가 보입니다.' if check else ''), (15, 14, 13), INK))
    return '\n'.join(out)


def _won(v):
    return (_korean(v) + ' 원') if abs(v) >= 1e4 else f'{v:,.0f}원'


def _breakeven(items, left, top, width, height, accent):
    """Break-even: "고정비|1.2억", "단가|2만 원", "변동비|8천 원" and optionally "판매량|1.5만 개" (expected or target;
    its unit names the axis). Revenue and total cost lines meet at the break-even point; the cards give the
    break-even volume and sales, the contribution margin ratio and, with a volume, the profit and margin of safety."""
    got = {}
    unit = '개'
    for item in items:
        name, _, value = str(item).partition('|')
        v = _amount(value)
        if v is None:
            raise ValueError(f'breakeven 항목은 "이름|값"입니다(고정비·단가·변동비·판매량): {item}')
        key = ('fixed' if '고정' in name else 'var' if '변동' in name else
               'volume' if any(w in name for w in ('판매량', '수량', '물량', '예상', '목표')) else
               'price' if any(w in name for w in ('단가', '판매가', '가격', '객단가')) else None)
        if key is None:
            raise ValueError(f'breakeven 항목 이름은 고정비·단가·변동비·판매량 중 하나입니다: {item}')
        got[key] = v
        m = re.search(r'[\d.,]+\s*(?:조|억|만|천)?\s*([가-힣A-Za-z]+)\s*$', value.strip())
        if key == 'volume' and m and m.group(1) != '원':
            unit = m.group(1)
    if not {'fixed', 'price', 'var'} <= set(got):
        raise ValueError('breakeven에는 고정비, 단가, 변동비가 모두 필요합니다(판매량은 선택).')
    fixed, price, var, volume = got['fixed'], got['price'], got['var'], got.get('volume')
    cm = price - var
    if cm <= 0:
        raise ValueError(f'단가({_won(price)})가 변동비({_won(var)})보다 커야 손익분기점이 있습니다.')
    bep = fixed / cm
    profit = volume * cm - fixed if volume else None
    safety = (volume - bep) / volume if volume else None
    vol = lambda v: (_korean(v) + ' ' if v >= 1e4 else f'{v:,.0f}') + unit
    out = [f'<!-- framework breakeven: bep {vol(bep)}, {_won(bep * price)}; margin {cm / price:.0%}'
           f'{f"; profit {_won(profit)}, margin of safety {safety:.0%}" if volume else ""}'
           f'{"; check: 손익분기 미달" if volume and volume < bep else ""} -->']
    side = width * 0.3
    axis = 64
    gx, gy = left + axis, top + 8
    gw, gh = width - side - axis - 30, height - 100
    xmax = max(bep * 1.8, (volume or 0) * 1.25)
    ymax = price * xmax
    px = lambda v: gx + v / xmax * gw
    py = lambda v: gy + gh - v / ymax * gh
    out.append(_box(gx, gy + gh, gw, 1.5, '#9AA3AD'))
    out.append(_box(gx, gy, 1.5, gh, '#9AA3AD'))
    for f in (0.5, 1):
        out.append(_box(gx, py(ymax * f), gw, 1, '#E1E5EA'))
        out.append(_text(left, py(ymax * f) - 9, axis - 8, 18, _won(ymax * f), 12, MUTED, False, 'right'))
        out.append(_text(px(xmax * f) - 50, gy + gh + 6, 100, 18, vol(xmax * f), 12, MUTED, False, 'center'))
    out.append(_text(gx, gy + gh + 28, gw, 20, f'판매량({unit}) →', 13, INK, True, 'center'))
    out.append(_step(1))
    for k, (label, color, h) in enumerate((('매출', accent, 4), ('총비용', INK, 3), (f'고정비 {_won(fixed)}', '#9AA3AD', 2))):
        lx = gx + 14 + k * 92  # a legend in the empty top-left corner: labels at the line ends would sit on the lines
        out.append(_box(lx, gy + 15 - h / 2, 18, h, color, 1))
        out.append(_text(lx + 24, gy + 6, 130 if k == 2 else 60, 18, label, 12, INK, k < 2))
    out.append(_segment(px(0), py(fixed), px(xmax), py(fixed), '#9AA3AD', '고정비', True, 2))
    out.append(_segment(px(0), py(fixed), px(xmax), py(fixed + var * xmax), INK, '총비용', False, 3))
    out.append(_step(2))
    out.append(_segment(px(0), py(0), px(xmax), py(ymax), accent, '매출', False, 3.5))
    out.append(_step(3))
    bx, by = px(bep), py(bep * price)
    out.append(_segment(bx, by, bx, gy + gh, '#B3261E', '손익분기 판매량', True, 1.5))
    out.append(_dot(bx, by, 8, '#B3261E', ';border:2.5px solid #FFFFFF'))
    out.append(_text(bx - 190, by - 30, 180, 20, f'손익분기 {vol(bep)}', 14, '#B3261E', True, 'right'))
    out.append(_text(px(bep * 0.45) - 30, py(fixed) - 28, 60, 18, '손실', 13, MUTED, True, 'center'))
    out.append(_text(px(bep + (xmax - bep) * 0.6) - 30, py(price * (bep + (xmax - bep) * 0.6)) + 16, 60, 18, '이익', 13,
                     _mix(accent, INK, 0.2), True, 'center'))
    if volume:
        vx = px(volume)
        out.append(_segment(vx, gy + 26, vx, gy + gh, _mix(accent, '#FFFFFF', 0.2), '예상 판매량', True, 1.5))  # starts under its label
        out.append(_text(vx - 70, gy + 4, 140, 18, f'예상 {vol(volume)}', 12, _mix(accent, INK, 0.2), True, 'center'))
    out.append(_step(4))
    cards = [('손익분기 판매량', vol(bep)), ('손익분기 매출', _won(bep * price)),
             ('공헌이익률', f'{cm / price:.0%} ({_won(cm)}/{unit})')]
    if volume:
        cards += [('예상 이익', _won(profit)), ('안전 한계율', f'{safety:.0%}')]
    sx = left + width - side + 10
    ch = min(78, (height - 8 * (len(cards) - 1)) / len(cards))
    for k, (label, value) in enumerate(cards):
        y = top + k * (ch + 8)
        bad = (label == '예상 이익' and profit < 0) or (label == '안전 한계율' and safety < 0)
        out.append(_box(sx, y, side - 10, ch, _mix('#FFFFFF', '#B3261E' if bad else accent, 0.08), 8))
        out.append(_text(sx + 14, y + 8, side - 38, 18, label, 13, MUTED, True))
        out.append(_text(sx + 14, y + 28, side - 38, ch - 34, value, 22 if len(value) < 14 else 17,
                         '#B3261E' if bad else _mix(accent, INK, 0.2), True))
    moves = []  # sensitivity: the same change on each lever, and how far the break-even point moves
    for label, p_, v_, f_ in (('단가 −10%', price * 0.9, var, fixed), ('변동비 +10%', price, var * 1.1, fixed),
                              ('고정비 +10%', price, var, fixed * 1.1)):
        moved = f_ / (p_ - v_) if p_ > v_ else None
        moves.append(f'{label} → {vol(moved)}({moved / bep - 1:+.0%})' if moved else f'{label} → 손익분기 없음')
    out[0] = out[0].replace(' -->', f'; sensitivity {moves[0]} -->')
    out.append(_step(5))
    out.append(_text(gx, gy + gh + 52, gw + 30, 18, '민감도: ' + ' · '.join(moves), 13, _mix(accent, INK, 0.25), True))
    if volume and volume < bep:
        out.append(_text(gx, top + height - 18, gw, 18, f'⚠ 예상 판매량이 손익분기보다 {1 - volume / bep:.0%} 적습니다: '
                         f'{vol(bep - volume)} 더 팔거나 고정비·변동비를 줄여야 합니다', 13, '#B3261E', True))
    return '\n'.join(out)


LOGIC = [('투입', 'Inputs'), ('활동', 'Activities'), ('산출', 'Outputs'), ('성과', 'Outcomes'), ('영향', 'Impact')]


def _logic(items, left, top, width, height, accent):
    """Logic model (사업 계획·정부 과제의 성과 체계): 투입, 활동, 산출, 성과, 영향, each "내용; 내용"; a line starting
    "지표:" is how that column is measured and goes to the indicator row. An optional sixth item is the
    assumptions and outside factors. Outcomes or impact without an indicator are reported."""
    if len(items) not in (5, 6):
        raise ValueError('logic은 5개(투입, 활동, 산출, 성과, 영향)이고 여섯째에 전제·외부 요인을 더할 수 있습니다.')
    cols = []
    for item in items[:5]:
        title, lines = _parse(item)
        kpi = [re.sub(r'^\s*(지표|KPI)\s*[:：]\s*', '', t, flags=re.I) for t in lines if re.match(r'\s*(지표|KPI)\s*[:：]', t, re.I)]
        body = [t for t in lines if not re.match(r'\s*(지표|KPI)\s*[:：]', t, re.I)]
        cols.append((title, body, kpi))
    missing = [LOGIC[i][0] for i in (3, 4) if not cols[i][2]]
    note = _parse(items[5])[1] if len(items) == 6 else []
    out = [f'<!-- framework logic{": check 지표 없음 " + ", ".join(missing) if missing else ""} -->']
    gap = 12
    cw = (width - gap * 4) / 5
    kh = 64 if any(c[2] for c in cols) or missing else 0
    nh = 46 if note else 0
    bh = height - 48 - (kh + 10 if kh else 0) - (nh + 10 if nh else 0)
    per = max(4, int((cw - 40) / (16 * 0.93)))  # as tall as the longest column needs at 16 px: room below for a takeaway
    bh = min(bh, max(150, 28 + 24 * max(sum(math.ceil((len(t) + 2) / per) for t in c[1]) for c in cols)))
    used = 48 + bh + (kh + 10 if kh else 0) + (nh + 10 if nh else 0)
    out[0] = out[0].replace(' -->', f'; free below from top {top + used + 24:.0f} -->')
    for i, (title, body, kpi) in enumerate(cols):
        out.append(_step(i + 1))
        x = left + i * (cw + gap)
        fill = _mix('#FFFFFF', accent, 0.12 + 0.07 * i)  # light tints with dark text, deepening toward impact
        out.append(f'<div data-pptx="shape" data-shape="chevron" style="position:absolute;left:{x:.0f}px;top:{top:.0f}px;'
                   f'width:{cw + gap + 4:.0f}px;height:40px;background:{fill};--tip:14px"></div>')
        out.append(_text(x + 16, top, cw - 18, 40, f'{title or LOGIC[i][0]} · {LOGIC[i][1]}', 14, _ink(fill), True, 'center'))
        y = top + 48
        out.append(_box(x, y, cw, bh, _mix('#FFFFFF', accent, 0.05 + 0.04 * i), 8))
        out.append(_bullets(x + 12, y + 12, cw - 24, bh - 20, body, INK, sizes=(16, 15, 14, 13, 12)))
        if kh and (kpi or i >= 3):  # inputs and activities need no indicator
            ky = y + bh + 10
            out.append(_box(x, ky, cw, kh, '#FFFFFF', 8, f';border:1.5px solid {"#B3261E" if not kpi else "#D5DBE1"}'))
            if kpi:
                out.append(_bullets(x + 10, ky + 6, cw - 20, kh - 10, kpi, _mix(accent, INK, 0.3), sizes=(13, 12, 11)))
            elif i >= 3:
                out.append(_text(x + 10, ky, cw - 20, kh, '지표 없음', 13, '#B3261E', True, 'center'))
    if note:
        y = top + used - nh
        out.append(_step(6))
        out.append(_box(left, y, width, nh, '#F3F5F7', 8))
        out.append(_text(left + 14, y, 140, nh, '전제 · 외부 요인', 13, MUTED, True))
        out.append(_wrap(left + 160, y + 6, width - 176, nh - 12, ' · '.join(note), (14, 13, 12), INK))
    return '\n'.join(out)


def _share(title):
    """'시장 침투 (40%)' -> ('시장 침투', 0.4); no "(N%)" -> (title, None)."""
    m = re.search(r'\s*\((\d+(?:\.\d+)?)\s*%\)\s*', title or '')
    return ((title[:m.start()] + title[m.end():]).strip(), float(m.group(1)) / 100) if m else (title, None)


def _rice(rows, left, top, width, height, accent):
    """RICE: reach × impact × confidence ÷ effort, highest first; low confidence is flagged."""
    scored = []
    for name, reach, impact, conf, effort in rows:
        if effort <= 0:
            raise ValueError(f'RICE 노력(인월)은 0보다 커야 합니다: {name}')
        scored.append((name, reach, impact, conf, effort, reach * impact * conf / effort))
    scored.sort(key=lambda r: -r[5])
    shaky = [r[0] for r in scored if r[3] < 0.5]
    out = [f'<!-- framework priority: RICE top {", ".join(r[0] for r in scored[:3])}'
           f'{"; check: 확신 50% 미만 " + ", ".join(shaky) if shaky else ""} -->']
    head, foot = 30, 40
    rh = min(58, (height - head - foot) / len(scored))
    best = scored[0][5] or 1
    narrow = width < 800  # a panel beside another part: names get more room, the formula moves to the note
    lab, bar_w = width * (0.36 if narrow else 0.3), width * (0.3 if narrow else 0.36)
    out.append(_text(left + 40, top, lab - 40, 22, '과제', 12, MUTED, True))
    out.append(_text(left + lab, top, bar_w, 22, 'RICE 점수' if narrow else 'RICE 점수 = 도달 × 영향 × 확신 ÷ 노력', 12, MUTED, True))
    out.append(_wrap(left + lab + bar_w + 24, top, width - lab - bar_w - 24, 22, '도달·영향·확신·노력', (12, 11, 10), MUTED, True))
    for n, (name, reach, impact, conf, effort, score) in enumerate(scored, 1):
        out.append(_step(n))
        y = top + head + (n - 1) * rh
        fill = accent if n <= 3 else '#8C96A1'
        out.append(_box(left, y + 2, width, rh - 4, _mix('#FFFFFF', accent, 0.07) if n <= 3 else '#F7F8FA', 8))
        out.append(_dot(left + 20, y + rh / 2, 12, fill))
        out.append(_text(left + 8, y + rh / 2 - 12, 24, 24, str(n), 12, _ink(fill), True, 'center'))
        out.append(_text(left + 40, y, lab - 48, rh, name, 15, INK, True))
        out.append(_box(left + lab, y + rh / 2 - 7, max(6, (bar_w - 70) * score / best), 14, fill, 4))
        out.append(_text(left + lab + bar_w - 64, y, 64, rh, f'{score:,.0f}' if score >= 10 else f'{score:.1f}', 15,
                         _mix(accent, INK, 0.25) if n <= 3 else INK, True, 'right'))
        detail = f'{_korean(reach) if reach >= 1e4 else f"{reach:,.0f}"} · {impact:g} · {conf:.0%} · {effort:g}'
        dw = width - lab - bar_w - 32
        out.append(_wrap(left + lab + bar_w + 24, y + (rh - 36) / 2, dw, 36, detail + ('\n확신 낮음' if conf < 0.5 else ''), (13, 12, 11),
                         '#8A5300' if conf < 0.5 else MUTED, conf < 0.5))
    out.append(_wrap(left, top + height - foot + 4, width, foot - 4, ('RICE = 도달 × 영향 × 확신 ÷ 노력 · ' if narrow else '')
                     + '영향 3 대단히 큼 · 2 큼 · 1 보통 · 0.5 작음 · 0.25 아주 작음 · 확신은 근거만큼(100% 자료, 80% 일부, 50% 짐작)',
                     (12, 11, 10), MUTED))
    return '\n'.join(out)
