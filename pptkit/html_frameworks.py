"""Planning frameworks as editable slides: SWOT, 3C, 4P, PEST(LE), five forces, business model canvas, lean canvas,
customer journey map, OKR.

`pptkit html framework swot "브랜드 인지도; 전국 매장망" "온라인 약함" ...` prints shapes and text boxes placed to the
pixel. Each argument is one block: "내용; 내용" or "제목|내용; 내용" to rename the block. The text size is the largest
that fits each block (15 to 12 px); a block that still overflows stops the preview, so long notes get cut down.
"""
import math
from html import escape

from .html_diagrams import _box, _icon, _ink, _mix, _text, progress

INK, MUTED = '#1B2430', '#4E5968'
BLOCKS = {
    'swot': [('S', '강점', 'Strengths', '#1E8E5A'), ('W', '약점', 'Weaknesses', '#C77A12'),
             ('O', '기회', 'Opportunities', '#2F6F9F'), ('T', '위협', 'Threats', '#C0392B')],
    '3c': [('users', '고객', 'Customer', None), ('building-2', '자사', 'Company', None), ('swords', '경쟁사', 'Competitor', None)],
    '4p': [('package', '제품', 'Product', None), ('tag', '가격', 'Price', None), ('store', '유통', 'Place', None),
           ('megaphone', '판촉', 'Promotion', None)],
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


def _parse(item):
    """'제목|가; 나' -> ('제목', ['가', '나']); '가; 나' -> (None, [...])."""
    title, _, body = str(item).rpartition('|') if '|' in str(item) else ('', '', str(item))
    lines = [t.strip() for t in body.replace('\n', ';').split(';') if t.strip()]
    return (title.strip() or None), lines


def _bullets(x, y, w, h, lines, color=INK, sizes=(15, 14, 13, 12)):
    """Bulleted lines in the largest size whose wrapped height fits (h), estimated the way Pretendard sets Korean."""
    if not lines:
        return ''
    for size in sizes:
        lh = round(size * 1.45)
        per = max(4, int((w - 4) / (size * 0.93)))
        rows = sum(math.ceil((len(t) + 2) / per) for t in lines)
        if rows * lh <= h:
            break
    body = '<br>'.join('• ' + escape(t) for t in lines)
    return (f'<p data-pptx="text" style="position:absolute;margin:0;left:{x:.0f}px;top:{y:.0f}px;width:{w:.0f}px;'
            f'height:{h:.0f}px;font-size:{size}px;line-height:{lh}px;color:{color};text-align:left">{body}</p>')


def _block(x, y, w, h, title, lines, accent, fill, eng=None, icon=None, letter=None, head=None):
    """A card: tinted body, a title row (letter badge or icon), bullets below."""
    out = [_box(x, y, w, h, fill, 10)]
    tx = x + 16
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


def _cards(kind, items, left, top, width, height, accent, cols):
    spec = BLOCKS[kind][:len(items)] if kind == 'pest' else BLOCKS[kind]
    if kind == 'pest' and len(items) not in (4, 6):
        raise ValueError('pest는 4개(PEST)나 6개(PESTLE) 항목입니다.')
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
        title, lines = _parse(item)
        x, y = left + (i % cols) * (w + gap), top + (i // cols) * (h + gap)
        head = color or accent
        out.append(_block(x, y, w, h, title or ko, lines, accent, _mix('#FFFFFF', head, 0.08), en,
                          icon=mark if not color else None, letter=mark if color else None, head=head if color else None))
    return '\n'.join(out)


def _canvas(kind, items, left, top, width, height, accent):
    spec, grid = BLOCKS[kind], (CANVAS if kind == 'bmc' else LEAN)
    if len(items) != len(spec):
        raise ValueError(f'{kind}는 칸 {len(spec)}개가 필요합니다(순서대로): ' + ', '.join(s[1] for s in spec))
    cw, rh, gap = width / 10, height / 4, 8
    out = [f'<!-- framework {kind} -->']
    centre = 3  # value proposition: the accent block
    for i, ((_, ko, en, _), item, (c, r, cs, rs)) in enumerate(zip(spec, items, grid)):
        title, lines = _parse(item)
        x, y = left + c * cw + gap / 2, top + r * rh + gap / 2
        w, h = cs * cw - gap, rs * rh - gap
        fill = _mix('#FFFFFF', accent, 0.16) if i == centre else '#F3F5F7'
        out.append(_box(x, y, w, h, fill, 8))
        out.append(_text(x + 12, y + 10, w - 24, 26, title or ko, 15, accent if i == centre else INK, True))
        out.append(_text(x + 12, y + 34, w - 24, 18, en, 10, MUTED))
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
    for i, ((_, ko, en, _), item, (x, y, w, h)) in enumerate(zip(spec, items, places)):
        title, lines = _parse(item)
        sid = f'f5-{i}'
        fill = _mix('#FFFFFF', accent, 0.16) if i == 0 else '#F3F5F7'
        out.append(_box(x, y, w, h, fill, 10).replace('<div ', f'<div id="{sid}" ', 1))
        out.append(_text(x + 14, y + 10, w - 28, 26, title or ko, 16, accent if i == 0 else INK, True))
        out.append(_text(x + 14, y + 34, w - 28, 18, en, 10, MUTED))
        out.append(_bullets(x + 14, y + 58, w - 28, h - 66, lines, sizes=(16, 15, 14, 13, 12)))
    for i, (a, b) in enumerate((('f5-1', 'top'), ('f5-2', 'bottom'), ('f5-3', 'left'), ('f5-4', 'right'))):
        side = {'top': ('bottom', 'top'), 'bottom': ('top', 'bottom'), 'left': ('right', 'left'), 'right': ('left', 'right')}[b]
        out.append(f'<div data-pptx="connector" id="f5-a{i}" data-from="{a}" data-to="f5-0" data-from-side="{side[0]}" '
                   f'data-to-side="{side[1]}" data-width="2" style="color:{accent}"></div>')
    return '\n'.join(out)


def _journey(items, left, top, width, height, accent):
    """Stages left to right; rows 행동, 접점, 감정 (a curve through scores -2..2), 불편, 기회.
    Each item: "단계|행동|접점|감정점수|불편|기회"."""
    from .sketch import _curve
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
    head, rows = 112, [('행동', 1.1), ('접점', 0.8), ('감정', 1.2), ('불편', 1.0), ('기회', 1.0)]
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
        h = unit * weight
        out.append(_box(left, y, head - 10, h, '#F3F5F7', 8))
        out.append(_text(left + 10, y, head - 30, h, label, 15, INK, True))
        for i, stage in enumerate(stages):
            x = left + head + i * cw
            if label == '감정':
                points.append((x + cw / 2, y + h / 2 - stage[3] / 2 * (h / 2 - 14)))
                continue
            text = {'행동': stage[1], '접점': stage[2], '불편': stage[4], '기회': stage[5]}[label]
            tint = {'불편': '#FBEDEC', '기회': _mix('#FFFFFF', accent, 0.1)}.get(label, '#FFFFFF')
            out.append(_box(x + 4, y, cw - 8, h, tint, 6, ';border:1px solid #E1E5EA'))
            out.append(_bullets(x + 12, y + 8, cw - 24, h - 14, [t.strip() for t in text.split(';') if t.strip()],
                                sizes=(14, 13, 12, 11)))
        if label == '감정':
            out.append(_box(left + head, y + h / 2, width - head, 1, '#C9D1D9'))  # neutral line
            x0, y0 = left + head, y
            rel = [(px - x0, py - y0) for px, py in points]
            out.append(f'<i data-pptx="vector" aria-label="감정 곡선" style="position:absolute;left:{x0:.0f}px;top:{y0:.0f}px;'
                       f'width:{width - head:.0f}px;height:{h:.0f}px;display:block;color:{accent}"><svg viewBox="0 0 {width - head:.1f} {h:.1f}" '
                       f'width="100%" height="100%" style="display:block"><path d="{_curve(rel)}" fill="none" stroke="currentColor" '
                       f'stroke-width="3" stroke-linecap="round"/></svg></i>')
            for (px, py), stage in zip(points, stages):
                c = '#1E8E5A' if stage[3] > 0.3 else '#C0392B' if stage[3] < -0.3 else '#8C96A1'
                out.append(_box(px - 8, py - 8, 16, 16, c, 8, ';border:2px solid #FFFFFF'))
        y += h + 8
    return '\n'.join(out)


def _okr(items, left, top, width, height, accent):
    """First item: "목표|설명"; then key results "결과|현재|목표" drawn as progress bars."""
    if len(items) < 2:
        raise ValueError('okr는 "목표|설명" 다음에 "핵심 결과|현재|목표"를 하나 이상 줍니다.')
    obj = [p.strip() for p in str(items[0]).split('|')] + ['']
    out = ['<!-- framework okr -->', _box(left, top, width, 92, accent, 12),
           _text(left + 24, top + 10, 120, 30, 'OBJECTIVE', 13, _mix('#FFFFFF', accent, 0.18), True),
           _text(left + 24, top + 36, width * 0.6, 44, obj[0], 26, _ink(accent), True)]
    if obj[1]:  # why this objective, at the right of the band
        out.append(_text(left + width * 0.62, top + 36, width * 0.38 - 24, 44, obj[1], 15, _mix(_ink(accent), accent, 0.2), False, 'right'))
    krs = items[1:]
    gap = 14
    rh = min(96, (height - 110 - gap * (len(krs) - 1)) / len(krs))
    for i, kr in enumerate(krs):
        parts = [p.strip() for p in str(kr).split('|')] + ['', '']
        try:
            now, goal = float(parts[1] or 0), float(parts[2] or 100)
        except ValueError:
            raise ValueError(f'핵심 결과의 현재·목표는 숫자입니다: {kr}')
        y = top + 110 + i * (rh + gap)
        out.append(_box(left, y, width, rh, '#F3F5F7', 10))
        out.append(_text(left + 20, y + 8, 80, 26, f'KR {i + 1}', 13, accent, True))
        out.append(_text(left + 20, y + 32, width * 0.5, rh - 40, parts[0], 17, INK, True))
        out.append(progress(round(now / goal * 100) if goal else 0, left + width * 0.55, y + rh / 2 - 2, width * 0.42, 14, accent))
        out.append(_text(left + width * 0.55, y + 8, width * 0.42 - 80, 22, f'{now:g} / {goal:g}', 13, MUTED))
    return '\n'.join(out)


KINDS = ('swot', '3c', '4p', 'pest', '5forces', 'bmc', 'lean', 'journey', 'okr')


def framework(kind, items, left=64, top=170, width=1152, height=480, accent='#1F3A68'):
    if kind not in KINDS:
        raise ValueError(f'프레임워크는 {", ".join(KINDS)} 중 하나입니다.')
    if kind == 'swot':
        return _cards(kind, items, left, top, width, height, accent, 2)
    if kind in ('3c', '4p'):
        return _cards(kind, items, left, top, width, height, accent, len(BLOCKS[kind]))
    if kind == 'pest':
        return _cards(kind, items, left, top, width, height, accent, 4 if len(items) == 4 else 3)
    if kind in ('bmc', 'lean'):
        return _canvas(kind, items, left, top, width, height, accent)
    if kind == '5forces':
        return _forces(items, left, top, width, height, accent)
    if kind == 'journey':
        return _journey(items, left, top, width, height, accent)
    return _okr(items, left, top, width, height, accent)
